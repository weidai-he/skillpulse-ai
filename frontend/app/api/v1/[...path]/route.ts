const allowed =
  /^(analytics\/(workspace|evaluations)|statistics\/(skills|salary)|career\/(ask|upload\/(docx|pdf)|match|search|prediction))$/;
async function forward(
  req: Request,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const endpoint = (await params).path.join("/");
  const post = req.method === "POST";
  if (!allowed.test(endpoint) || post !== endpoint.startsWith("career/"))
    return new Response(null, { status: 404 });
  if (post && req.headers.get("sec-fetch-site") === "cross-site")
    return new Response(null, { status: 403 });
  try {
    const res = await fetch(
      (process.env.API_ORIGIN || "http://127.0.0.1:8000") +
        "/api/v1/" +
        endpoint +
        new URL(req.url).search,
      {
        method: req.method,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(45000),
        ...(post
          ? {
              body: req.body,
              duplex: "half",
              headers: {
                "content-type":
                  req.headers.get("content-type") || "application/json",
              },
            }
          : {}),
      },
    );
    return Response.json(await res.json(), {
      status: res.status,
      headers: { "Cache-Control": "private, no-store" },
    });
  } catch {
    return Response.json(
      { detail: "Service unavailable. Check the API connection." },
      { status: 502 },
    );
  }
}
export { forward as GET, forward as POST };
