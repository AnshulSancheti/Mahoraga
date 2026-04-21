function apiBaseWithoutTrailingApi() {
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "/api";

  if (apiBase.startsWith("http://") || apiBase.startsWith("https://")) {
    const parsed = new URL(apiBase);
    parsed.pathname = parsed.pathname.replace(/\/api\/?$/, "");
    return parsed.toString().replace(/\/+$/, "");
  }

  return apiBase.replace(/\/api\/?$/, "");
}

export function resolvePublicStorageUrl(url: string) {
  if (url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }

  return `${apiBaseWithoutTrailingApi()}${url}`;
}
