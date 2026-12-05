import { readFile } from "node:fs/promises";

const worker = "second-source";
const script = "/workers/scripts/" + worker;

export function cloudflareApi(account, token) {
  return async (path, {method = "GET", body, headers = {}} = {}) => {
    const form = body instanceof FormData;
    const response = await fetch("https://api.cloudflare.com/client/v4/accounts/" + account + path, {
      method, redirect: "error", signal: AbortSignal.timeout(90_000),
      headers: {Authorization: "Bearer " + token, ...(!form && body && {"Content-Type": "application/json"}), ...headers},
      body: form ? body : JSON.stringify(body),
    });
    const reply = await response.json().catch(() => ({}));
    if (!response.ok || reply.success !== true) {
      const details = reply.errors?.map(error => error.code + " " + error.message).join(", ");
      throw new Error(method + " " + path + " failed (HTTP " + response.status + ")" + (details ? " — " + details : ""));
    }
    return reply.result;
  };
}

export async function deploy(api) {
  const form = new FormData();
  form.set("metadata", JSON.stringify({
    main_module: "worker.js", compatibility_date: "2026-12-01",
    keep_bindings: ["secret_text", "secret_key"],
  }));
  const source = await readFile(new URL("../../../deploy/cloudflare/worker.js", import.meta.url));
  form.set("worker.js", new Blob([source], {type: "application/javascript+module"}), "worker.js");
  await api(script + "?bindings_inherit=strict", {method: "PUT", body: form});
  await api(script + "/subdomain", {method: "POST", body: {enabled: true, previews_enabled: false}});
}
