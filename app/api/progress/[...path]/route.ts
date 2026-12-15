import { NextResponse, type NextRequest } from "next/server";
import { createClient } from "../../../../lib/supabase/server";

type RouteContext = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: RouteContext) {
  const backend = process.env.MINDLOOM_API_URL?.replace(/\/$/, "");
  if (!backend) return NextResponse.json({ detail: "Progress API is not configured." }, { status: 503 });

  const supabase = await createClient();
  const { data: verified, error: verifyError } = await supabase.auth.getUser();
  const { data: sessionData, error: sessionError } = await supabase.auth.getSession();
  const token = sessionData.session?.access_token;
  if (verifyError || sessionError || !verified.user || !token) {
    return NextResponse.json({ detail: "Sign in is required." }, { status: 401 });
  }

  const { path } = await context.params;
  if (!path.length || path.some(part => !/^[a-zA-Z0-9_-]+$/.test(part))) {
    return NextResponse.json({ detail: "Invalid progress route." }, { status: 400 });
  }

  const upstreamUrl = new URL(`${backend}/api/progress/${path.join("/")}`);
  request.nextUrl.searchParams.forEach((value, key) => upstreamUrl.searchParams.append(key, value));
  const headers = new Headers({ Authorization: `Bearer ${token}` });
  let body: string | undefined;
  if (request.method !== "GET" && request.method !== "HEAD") {
    body = await request.text();
    if (body.length > 32_000) return NextResponse.json({ detail: "Request is too large." }, { status: 413 });
    if (body) headers.set("Content-Type", request.headers.get("content-type") || "application/json");
  }

  try {
    const upstream = await fetch(upstreamUrl, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(15_000),
    });
    const contentType = upstream.headers.get("content-type") || "application/json";
    return new NextResponse(await upstream.arrayBuffer(), {
      status: upstream.status,
      headers: { "Content-Type": contentType, "Cache-Control": "private, no-store" },
    });
  } catch {
    return NextResponse.json({ detail: "Progress service is temporarily unavailable." }, { status: 503 });
  }
}

export const GET = forward;
export const POST = forward;
