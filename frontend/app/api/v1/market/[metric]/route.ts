export async function GET(
  request: Request,
  { params }: { params: Promise<{ metric: string }> },
) {
  const { metric } = await params;
  if (
    !["summary", "occupations", "states", "skills", "salaries"].includes(metric)
  )
    return new Response(null, { status: 404 });
  try {
    const upstream = await fetch(
      (process.env.API_ORIGIN || "http://127.0.0.1:8000") +
        "/api/v1/market/" +
        metric +
        new URL(request.url).search,
      { cache: "no-store", signal: AbortSignal.timeout(10000) },
    );
    return Response.json(await upstream.json(), { status: upstream.status });
  } catch {
    return Response.json({ detail: "Service unavailable" }, { status: 502 });
  }
}
