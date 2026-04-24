const API_BASE = "/api";

async function request(path, token, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || "エラーが発生しました");
  }
  return data;
}

export function getMe(token) {
  return request("/me", token);
}

export function getAuditLogs(token, page = 1, perPage = 50) {
  return request(`/audit-logs?page=${page}&per_page=${perPage}`, token);
}

export function logout(token) {
  return request("/logout", token, { method: "POST" });
}
