// Only the container's private outbound binding invokes this handler.
const file = /^\/files\/(live-[0-9a-f]{32}\.rl)$/;

export async function archive(request, env) {
  const url = new URL(request.url);
  const bucket = env.INVESTIGATIONS;
  if (request.method === "GET" && url.pathname === "/files") {
    const page = await bucket.list({prefix: "cases/", cursor: url.searchParams.get("cursor") || undefined});
    return Response.json({
      files: page.objects.map(({key}) => key.slice("cases/".length)),
      cursor: page.truncated ? page.cursor : null,
    });
  }
  const match = file.exec(url.pathname);
  if (!match) return new Response(null, {status: 404});
  const key = "cases/" + match[1];
  if (request.method === "PUT") {
    try {
      await bucket.put(key, request.body);
    } catch (error) {
      console.error("R2 checkpoint failed", error.message);
      return new Response(null, {status: 503});
    }
    return new Response(null, {status: 204});
  }
  if (request.method === "GET") {
    const object = await bucket.get(key);
    return object ? new Response(object.body) : new Response(null, {status: 404});
  }
  return new Response(null, {status: 405});
}
