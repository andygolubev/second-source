import assert from "node:assert/strict";
import test from "node:test";
import { cloudflareApi, deploy } from "./release.mjs";
import worker from "../../../deploy/cloudflare/worker.js";

const edge = "https://second-source.andygolubev.workers.dev";
const origin = "https://backend.second-source.info";
const script = "/workers/scripts/second-source";

test("deploy uploads only the Worker and enables its public URL", async () => {
  const calls = [];
  await deploy(async (path, {method, body}) => {
    calls.push([method, path]);
    if (method === "PUT") {
      assert.deepEqual([...body.keys()], ["metadata", "worker.js"]);
      const metadata = JSON.parse(body.get("metadata"));
      assert.deepEqual(metadata.keep_bindings, ["secret_text", "secret_key"]);
      assert.equal(metadata.main_module, "worker.js");
      assert.equal(metadata.containers, undefined);
      assert.equal(body.get("worker.js").type, "application/javascript+module");
    } else {
      assert.deepEqual(body, {enabled: true, previews_enabled: false});
    }
  });
  assert.deepEqual(calls, [["PUT", script + "?bindings_inherit=strict"], ["POST", script + "/subdomain"]]);
});

test("release stops on a denied upload", async t => {
  const paths = [];
  t.mock.method(globalThis, "fetch", async (url, opts) => {
    assert.equal(opts.headers.Authorization, "Bearer fixture");
    paths.push(url);
    return Response.json({success: false, errors: [{code: 10000, message: "Authentication error"}]}, {status: 403});
  });
  await assert.rejects(deploy(cloudflareApi("account", "fixture")), /HTTP 403/);
  assert.equal(paths.length, 1);
});

test("browser writes reach the fixed backend with same-origin validation", async t => {
  const upstream = t.mock.method(globalThis, "fetch", async (req, opts) => {
    assert.equal(req.url, origin + "/api/research?check=1");
    assert.equal(req.headers.get("Origin"), origin);
    assert.equal(req.headers.get("Host"), null);
    assert.equal(await req.text(), '{"question":"test"}');
    assert.equal(opts.redirect, "manual");
    return new Response(null, {status: 204});
  });
  const post = site => new Request(edge + "/api/research?check=1", {
    method: "POST", headers: {Origin: site, Host: new URL(edge).host}, body: '{"question":"test"}',
  });
  assert.equal((await worker.fetch(post("https://other.example"))).status, 403);
  assert.equal((await worker.fetch(post(edge))).status, 204);
  assert.equal(upstream.mock.callCount(), 1);
});

test("downloads stream unchanged and origin redirects stay on the public hostname", async t => {
  const bytes = new Uint8Array([0, 127, 255]);
  t.mock.method(globalThis, "fetch", async req => {
    assert.equal(new URL(req.url).origin, origin);
    if (req.url.endsWith("/export")) return new Response(bytes, {headers: {"Content-Disposition": "attachment"}});
    return Response.redirect(origin + "/?new=1", 302);
  });
  const download = await worker.fetch(new Request(edge + "/api/gallery-apophis/export"));
  assert.deepEqual(new Uint8Array(await download.arrayBuffer()), bytes);
  assert.equal(download.headers.get("Content-Disposition"), "attachment");
  const result = await worker.fetch(new Request(edge + "/?case=old&new=1"));
  assert.equal(result.headers.get("Location"), edge + "/?new=1");
});
