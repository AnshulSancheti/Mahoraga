function backendBaseUrl() {
  const raw = process.env.INTERNAL_API_URL || process.env.BACKEND_URL;

  if (!raw && process.env.NODE_ENV === "production") {
    throw new Error("INTERNAL_API_URL or BACKEND_URL is required for the production API proxy");
  }

  const fallback =
    process.env.NEXT_PUBLIC_API_URL?.replace(/\/api\/?$/, "") ||
    "http://localhost:8000";

  return (raw || fallback).replace(/\/+$/, "");
}

export async function proxyToBackend(
  request: Request,
  pathParts: string[] | undefined,
  prefix: "api" | "storage",
) {
  const incomingUrl = new URL(request.url);
  const path = pathParts?.join("/") || "";
  const targetUrl = new URL(`/${prefix}/${path}${incomingUrl.search}`, backendBaseUrl());

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("content-length");
  const appApiKey = process.env.INTERNAL_APP_API_KEY || process.env.APP_API_KEY;
  if (appApiKey) {
    headers.set("X-App-Key", appApiKey);
  }

  const init: RequestInit = {
    method: request.method,
    headers,
    redirect: "manual",
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
    (init as RequestInit & { duplex: "half" }).duplex = "half";
  }

  const response = await fetch(targetUrl, init);
  const responseHeaders = new Headers(response.headers);
  responseHeaders.delete("content-encoding");
  responseHeaders.delete("content-length");

  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers: responseHeaders,
  });
}
