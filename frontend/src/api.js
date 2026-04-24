const API_BASE = "/api";

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...options.headers };
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || "エラーが発生しました");
  }
  return data;
}

export function login(employeeId, password) {
  return request("/login", {
    method: "POST",
    body: JSON.stringify({ employee_id: employeeId, password }),
  });
}

export function verifyMfa(mfaToken, code) {
  return request("/mfa/verify", {
    method: "POST",
    body: JSON.stringify({ mfa_token: mfaToken, code }),
  });
}

export function setupMfa(setupToken) {
  return request("/mfa/setup", {
    method: "POST",
    body: JSON.stringify({ setup_token: setupToken }),
  });
}

export function confirmMfaSetup(setupToken, code) {
  return request("/mfa/setup/confirm", {
    method: "POST",
    body: JSON.stringify({ setup_token: setupToken, code }),
  });
}

export function logout() {
  return request("/logout", { method: "POST" });
}

export function getMe() {
  return request("/me");
}
