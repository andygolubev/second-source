const backend = "https://backend.second-source.info";

export default {
  async fetch(request) {
    const publicUrl = new URL(request.url);
    if (publicUrl.origin === backend) {
      return new Response("Route this hostname directly to the Nebius VM.", {status: 508});
    }
    const target = new URL(backend);
    target.pathname = publicUrl.pathname;
    target.search = publicUrl.search;
    const forwarded = new Request(target, request);
    forwarded.headers.delete("Host");
    const origin = request.headers.get("Origin");
    if (origin && request.method !== "GET" && request.method !== "HEAD") {
      if (origin !== publicUrl.origin) return new Response(null, {status: 403});
      forwarded.headers.set("Origin", backend);
    }
    const response = await fetch(forwarded, {redirect: "manual"});
    const location = response.headers.get("Location");
    if (response.status >= 300 && response.status < 400 && location) {
      const to = new URL(location, target);
      if (to.origin === backend) {
        const redirect = new Response(response.body, response);
        redirect.headers.set("Location", publicUrl.origin + to.pathname + to.search + to.hash);
        return redirect;
      }
    }
    return response;
  },
};
