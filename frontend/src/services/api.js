const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
const AUTH_STORAGE_KEY = "careerfit_auth_session";

export function readStoredAuthSession() {
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || !parsed.user) {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
      return null;
    }
    if (parsed.expiresAt && parsed.expiresAt <= Date.now()) {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function writeStoredAuthSession({ user, accessToken, expiresInSeconds }) {
  try {
    const existing = readStoredAuthSession();
    const ttlMs = (expiresInSeconds || 3600) * 1000;
    window.localStorage.setItem(
      AUTH_STORAGE_KEY,
      JSON.stringify({
        user,
        accessToken: accessToken !== undefined ? accessToken : existing?.accessToken || null,
        expiresAt: Date.now() + ttlMs,
      })
    );
  } catch {
    // Ignore storage quota or private-mode errors.
  }
}

export function updateStoredAuthUser(user) {
  if (!user) {
    clearStoredAuthSession();
    return;
  }
  const existing = readStoredAuthSession();
  try {
    window.localStorage.setItem(
      AUTH_STORAGE_KEY,
      JSON.stringify({
        user,
        accessToken: existing?.accessToken || null,
        expiresAt: existing?.expiresAt || Date.now() + 3600 * 1000,
      })
    );
  } catch {
    // Ignore storage errors.
  }
}

export function clearStoredAuthSession() {
  try {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
  } catch {
    // Ignore storage errors.
  }
}

async function handleResponse(response) {
  if (response.status === 204) {
    return null;
  }
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    if (response.status === 401 && readStoredAuthSession() && typeof window !== "undefined") {
      clearStoredAuthSession();
      window.dispatchEvent(new Event("careerfit:unauthorized"));
    }
    let message = `Request failed with status ${response.status}`;
    if (data && typeof data === "object") {
      if (Array.isArray(data.detail)) {
        message = data.detail.map((err) => err.msg || String(err)).join(" ");
      } else if (data.detail) {
        message = data.detail;
      }
    } else if (typeof data === "string" && data) {
      message = data;
    }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  return data;
}

function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Authorization")) {
    const stored = readStoredAuthSession();
    if (stored?.accessToken) {
      headers.set("Authorization", `Bearer ${stored.accessToken}`);
    }
  }
  return fetch(`${API_BASE}${url}`, {
    credentials: "include",
    ...options,
    headers,
  });
}

// ---------- Authentication Endpoints ----------

export async function registerUser(payload) {
  const res = await apiFetch("/api/v1/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function loginUser(payload) {
  const res = await apiFetch("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function logoutUser() {
  const res = await apiFetch("/api/v1/auth/logout", {
    method: "POST",
  });
  return handleResponse(res);
}

export async function fetchCurrentUser() {
  const res = await apiFetch("/api/v1/auth/me");
  return handleResponse(res);
}

export async function requestPasswordReset(email) {
  const res = await apiFetch("/api/v1/auth/forgot-password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  return handleResponse(res);
}

export async function confirmPasswordReset(payload) {
  const res = await apiFetch("/api/v1/auth/reset-password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

// ---------- CareerFit AI Matching Endpoints ----------

export async function checkHealth() {
  const res = await apiFetch("/health");
  return handleResponse(res);
}

export async function analyzeResume({
  file,
  resumeId,
  jobDescription,
  jobDescriptionId,
  jobTitle,
  companyName,
  weights,
}) {
  const formData = new FormData();
  if (file) {
    formData.append("resume_file", file);
  }
  if (resumeId) {
    formData.append("resume_id", resumeId);
  }
  if (jobDescription && jobDescription.trim()) {
    formData.append("job_description", jobDescription.trim());
  }
  if (jobDescriptionId) {
    formData.append("job_description_id", jobDescriptionId);
  }
  if (jobTitle && jobTitle.trim()) {
    formData.append("job_title", jobTitle.trim());
  }
  if (companyName && companyName.trim()) {
    formData.append("company_name", companyName.trim());
  }
  if (weights) {
    formData.append("weights", JSON.stringify(weights));
  }

  const res = await apiFetch("/api/v1/analyze", {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function fetchAnalysisHistory() {
  const res = await apiFetch("/api/v1/analyses");
  return handleResponse(res);
}

export async function fetchAnalysisById(analysisId) {
  const res = await apiFetch(`/api/v1/analyses/${analysisId}`);
  return handleResponse(res);
}

export function getAnalysisPdfUrl(analysisId) {
  return `${API_BASE}/api/v1/analyses/${analysisId}/report.pdf`;
}

export async function deleteAnalysisById(analysisId) {
  const res = await apiFetch(`/api/v1/analyses/${analysisId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function compareAnalyses(analysisIds) {
  const res = await apiFetch("/api/v1/analyses/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ analysis_ids: analysisIds }),
  });
  return handleResponse(res);
}

export async function fetchResumes() {
  const res = await apiFetch("/api/v1/resumes");
  return handleResponse(res);
}

export async function fetchJobDescriptions() {
  const res = await apiFetch("/api/v1/job-descriptions");
  return handleResponse(res);
}

export async function deleteResumeById(resumeId) {
  const res = await apiFetch(`/api/v1/resumes/${resumeId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function deleteJobDescriptionById(jdId) {
  const res = await apiFetch(`/api/v1/job-descriptions/${jdId}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function fetchMlEvaluation() {
  const res = await apiFetch("/api/v1/ml/evaluation");
  return handleResponse(res);
}
