import { readFile } from "node:fs/promises";
import { setTimeout as wait } from "node:timers/promises";

const registry = "registry.cloudflare.com";
const worker = "second-source";
const script = "/workers/scripts/" + worker;
const app = "second-source-reader";

export function cloudflareApi(account, token) {
  return async (path, {method = "GET", body, optional = false, headers = {}} = {}) => {
    const form = body instanceof FormData;
    const response = await fetch("https://api.cloudflare.com/client/v4/accounts/" + account + path, {
      method, redirect: "error", signal: AbortSignal.timeout(90_000),
      headers: {Authorization: "Bearer " + token, ...(!form && body && {"Content-Type": "application/json"}), ...headers},
      body: form ? body : JSON.stringify(body),
    });
    if (optional && response.status === 404) return null;
    const reply = await response.json().catch(() => ({}));
    if (!response.ok || reply.success !== true) {
      const details = reply.errors?.map(error => error.code + " " + error.message).join(", ");
      throw new Error(method + " " + path + " failed (HTTP " + response.status + ")" + (details ? " — " + details : ""));
    }
    return reply.result;
  };
}

async function storageBinding(api) {
  const settings = await api(script + "/settings", {optional: true});
  const current = settings?.bindings?.find(binding => binding.name === "INVESTIGATIONS");
  if (current) {
    if (current.type !== "r2_bucket" || !current.bucket_name) throw new Error("Unexpected INVESTIGATIONS binding.");
    return current;
  }
  const name = "second-source-investigations";
  if (!await api("/r2/buckets/" + name, {optional: true})) {
    await api("/r2/buckets", {method: "POST", body: {name}});
  }
  return {name: "INVESTIGATIONS", type: "r2_bucket", bucket_name: name};
}

async function prepareImage(api, image, sleep) {
  for (let i = 0; i < 120; i++) {
    const result = await api("/containers/image-preparations", {method: "POST", body: {image}});
    if (result.status === "ready") return;
    if (result.status !== "pending") throw new Error(result.reason || "Container image preparation failed.");
    await sleep(5000);
  }
  throw new Error("Timed out waiting for the uploaded image to be ready.");
}

async function workerUpload(image, storage) {
  const form = new FormData();
  form.set("metadata", JSON.stringify({
    main_module: "worker.js", compatibility_date: "2026-12-01",
    keep_bindings: ["secret_text", "secret_key"],
    bindings: [storage, {name: "READER", type: "durable_object_namespace", class_name: "Reader"},
      {name: "RELEASE", type: "version_metadata"}],
    exports: {Reader: {type: "durable-object", storage: "sqlite"}},
    containers: [{name: app, class_name: "Reader", images: {app: image}}],
  }));
  for (const name of ["worker.js", "archive.js"]) {
    const file = await readFile(new URL("../../../deploy/cloudflare/" + name, import.meta.url));
    form.set(name, new Blob([file], {type: "application/javascript+module"}), name);
  }
  return form;
}

export async function deploy(api, pushImage, sleep = wait) {
  const storage = await storageBinding(api);
  console.log("Publishing the tested container image");
  const credentials = await api("/containers/registries/" + registry + "/credentials", {
    method: "POST", body: {expiration_minutes: 15, permissions: ["push", "pull"]},
  });
  const image = await pushImage(credentials, registry);
  await prepareImage(api, image, sleep);

  console.log("Uploading the Worker and binding the prepared image");
  const uploaded = await api(script + "?bindings_inherit=strict", {
    method: "PUT", body: await workerUpload(image, storage),
  });
  // Script uploads can return the version UUID without its hyphens.
  const version = uploaded.deployment_id?.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, "$1-$2-$3-$4-$5");
  if (!version || !/^[a-f0-9-]{36}$/i.test(version)) throw new Error("Worker upload returned no version ID.");
  let released;
  for (let attempt = 0; attempt < 10 && !released; attempt++) {
    released = await api(script + "/versions/" + version, {optional: true});
    if (!released) await sleep(2000);
  }
  const namespace = released?.resources?.bindings?.find(b =>
    b.name === "READER" && b.type === "durable_object_namespace" && b.class_name === "Reader")?.namespace_id;
  if (!namespace) throw new Error("The uploaded Worker version has no Reader namespace.");
  const application = await api("/containers/applications/" + encodeURIComponent(namespace), {optional: true});
  if (!application) {
    await api("/containers/applications", {method: "POST", body: {
      name: app, scheduling_policy: "durable_object", durable_objects: {namespace_id: namespace},
    }});
  } else if (application.name !== app || application.scheduling_policy !== "durable_object" ||
             application.durable_objects?.namespace_id !== namespace) {
    throw new Error("The Reader namespace is already attached to a different Container application.");
  }
  await api(script + "/subdomain", {method: "POST", body: {enabled: true, previews_enabled: false}});
}
