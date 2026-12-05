import { DurableObject, WorkerEntrypoint } from "cloudflare:workers";
import { archive } from "./archive.js";

export class CaseArchive extends WorkerEntrypoint {
  fetch(request) {
    return archive(request, this.env);
  }
}

export class Reader extends DurableObject {
  async startReader() {
    const container = this.ctx.container;
    this.ready = false;
    // A deployment can change the app image or its runtime secrets.
    if (container.running && await this.ctx.storage.get("release") !== this.env.RELEASE.id) {
      await container.destroy();
    }
    if (!container.running) {
      await container.interceptOutboundHttp("investigations.internal", this.ctx.exports.CaseArchive);
      container.start({
        image: container.images.app, instance: "basic", enableInternet: true,
        env: {
          SECOND_SOURCE_CLOUDFLARE: "1",
          TAVILY_API_KEY: this.env.TAVILY_API_KEY || "",
          NEBIUS_TOKEN_FACTORY_API_KEY: this.env.NEBIUS_TOKEN_FACTORY_API_KEY || "",
        },
      });
      await container.setInactivityTimeout(15 * 60 * 1000);
      await this.ctx.storage.put("release", this.env.RELEASE.id);
    }
    for (let attempt = 0; attempt < 120; attempt++) {
      try {
        const response = await container.getTcpPort(8765).fetch("http://container/");
        await response.body?.cancel();
        if (response.ok) {
          this.ready = true;
          return;
        }
      } catch {
        // The process may still be restoring closed investigation files.
      }
      await scheduler.wait(500);
    }
    throw new Error("Reader did not become ready");
  }

  async fetch(request) {
    const container = this.ctx.container;
    if (!this.ready || !container.running) {
      this.starting ??= this.startReader().finally(() => { this.starting = null; });
      await this.starting;
    }
    await container.setInactivityTimeout(15 * 60 * 1000);
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("Host");
    return container.getTcpPort(8765).fetch(forwarded);
  }
}

export default {
  async fetch(request, env) {
    // Flask also checks browser writes on the direct Docker and localhost paths.
    // Here the public HTTPS origin is known before forwarding to a container port.
    const origin = request.headers.get("Origin");
    if (origin && request.method !== "GET" && request.method !== "HEAD") {
      if (origin !== new URL(request.url).origin) return new Response(null, {status: 403});
      request = new Request(request);
      request.headers.delete("Origin");
    }
    return env.READER.getByName("second-source").fetch(request);
  },
};
