const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export function resolveApiUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

export function getApiModeLabel() {
  if (!API_BASE) {
    return "Same-Origin (/api via Reverse Proxy)";
  }
  return API_BASE;
}

async function parseErrorResponse(res) {
  let detail = `HTTP ${res.status} ${res.statusText}`;
  try {
    const contentType = res.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      const data = await res.json();
      if (data && data.detail) {
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } else {
      const text = (await res.text()).trim();
      if (text) detail = text.slice(0, 220);
    }
  } catch {
    // Keep default HTTP status message
  }
  const err = new Error(detail);
  err.status = res.status;
  return err;
}

export async function fetchHealth() {
  const res = await fetch(resolveApiUrl("/health"), {
    method: "GET",
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  return res.json();
}

export async function detectImage(file, confidence) {
  const formData = new FormData();
  formData.append("file", file);

  const url = resolveApiUrl(`/api/detect/image?confidence=${encodeURIComponent(confidence)}`);
  const res = await fetch(url, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  return res.json();
}

export async function detectVideo(file, confidence) {
  const formData = new FormData();
  formData.append("file", file);

  const url = resolveApiUrl(`/api/detect/video?confidence=${encodeURIComponent(confidence)}`);
  const res = await fetch(url, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }
  return res.json();
}
