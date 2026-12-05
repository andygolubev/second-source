import assert from "node:assert/strict";
import test from "node:test";
import { deploy, cloudflareApi } from "./release.mjs";

const script = "/workers/scripts/second-source";
const credentialsPath = "/containers/registries/registry.cloudflare.com/credentials";
const image = "registry.cloudflare.com/account/second-source@sha256:" + "a".repeat(64);
const version = "12345678-1234-5678-1234-567812345678";
const bucket = {name: "INVESTIGATIONS", type: "r2_bucket", bucket_name: "existing-cases"};
const application = {name: "second-source-reader", scheduling_policy: "durable_object",
  durable_objects: {namespace_id: "namespace"}};

for (const existing of [false, true]) {
  test(existing ? "redeploy reuses the bound resources" : "first deploy creates storage and attaches the image", async () => {
    let polls = 0;
    const created = [];
    let enabled = false;
    async function api(path, options = {}) {
      if (path === script + "/settings") return {bindings: existing ? [bucket] : []};
      if (path === "/r2/buckets/second-source-investigations") return null;
      if (path === "/r2/buckets" || path === "/containers/applications") {
        assert.equal(options.method, "POST");
        created.push(options.body);
        return {};
      }
      if (path === credentialsPath) return {username: "fixture", password: "fixture"};
      if (path === "/containers/image-preparations") {
        assert.deepEqual(options.body, {image});
        return {status: ++polls === 1 ? "pending" : "ready"};
      }
      if (path === script + "?bindings_inherit=strict") {
        assert.equal(polls, 2);
        assert.equal(options.method, "PUT");
        const form = options.body;
        const metadata = JSON.parse(form.get("metadata"));
        assert.deepEqual(metadata.keep_bindings, ["secret_text", "secret_key"]);
        assert.deepEqual(metadata.containers[0].images, {app: image});
        assert.deepEqual(metadata.bindings[0], existing ? bucket : {...bucket, bucket_name: "second-source-investigations"});
        assert.equal(form.get("worker.js").type, "application/javascript+module");
        assert.match(await form.get("worker.js").text(), /from "\.\/archive\.js"/);
        assert.match(await form.get("archive.js").text(), /export async function archive/);
        return {deployment_id: version.replaceAll("-", "")};
      }
      if (path === script + "/versions/" + version) return {resources: {bindings: [
        {name: "READER", class_name: "Reader", type: "durable_object_namespace", namespace_id: "namespace"},
      ]}};
      if (path === "/containers/applications/namespace") return existing ? application : null;
      if (path === script + "/subdomain") {
        assert.deepEqual(options.body, {enabled: true, previews_enabled: false});
        enabled = true;
        return {};
      }
      assert.fail("Unexpected API request " + path);
    }
    await deploy(api, (credentials, registry) => {
      assert.equal(credentials.username, "fixture");
      assert.equal(registry, "registry.cloudflare.com");
      return image;
    }, async () => {});
    assert.equal(enabled, true);
    assert.deepEqual(created, existing ? [] : [{name: "second-source-investigations"}, application]);
  });
}

test("image preparation failure stops before Worker upload", async () => {
  const calls = [];
  await assert.rejects(deploy(async path => {
    calls.push(path);
    if (path === script + "/settings") return {bindings: [bucket]};
    if (path === credentialsPath) return {};
    if (path === "/containers/image-preparations") return {status: "error", reason: "Invalid image"};
    assert.fail("Unexpected API request " + path);
  }, () => image), /Invalid image/);
  assert.equal(calls.length, 3);
});

test("REST calls use the account and bearer token and distinguish a missing resource from denied access", async t => {
  const responses = [404, 403, 200];
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url, "https://api.cloudflare.com/client/v4/accounts/account/r2/buckets");
    assert.equal(options.headers.Authorization, "Bearer test-value");
    const status = responses.shift();
    return Response.json({success: status === 200, result: {name: "cases"}}, {status});
  });
  const api = cloudflareApi("account", "test-value");
  assert.equal(await api("/r2/buckets", {optional: true}), null);
  await assert.rejects(api("/r2/buckets", {optional: true}), /HTTP 403/);
  assert.deepEqual(await api("/r2/buckets"), {name: "cases"});
});
