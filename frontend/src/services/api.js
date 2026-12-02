const API_BASE = import.meta.env.VITE_API_BASE_URL || "";
const TOKEN_STORAGE_KEY = "careerfit_auth_token";

export function getStoredToken() {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

export function setStoredToken(token) {
  try {
    if (token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

function authHeaders(extra = {}) {
  const token = getStoredToken();
  if (!token) return extra;
  return { ...extra, Authorization: `Bearer ${token}` };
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
    if (response.status === 401) {
      setStoredToken("");
    }
    const message =
      (data && typeof data === "object" && data.detail) ||
      (typeof data === "string" && data) ||
      `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return data;
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}

export async function registerUser({ name, email, password }) {
  const res = await fetch(`${API_BASE}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password }),
  });
  const data = await handleResponse(res);
  if (data?.access_token) {
    setStoredToken(data.access_token);
  }
  return data;
}

export async function loginUser({ email, password }) {
  const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  const data = await handleResponse(res);
  if (data?.access_token) {
    setStoredToken(data.access_token);
  }
  return data;
}

export async function fetchCurrentUser() {
  const res = await fetch(`${API_BASE}/api/v1/auth/me`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export function logoutUser() {
  setStoredToken("");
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
  if (jobDescriptionId) {
    formData.append("job_description_id", jobDescriptionId);
  } else if (jobDescription) {
    formData.append("job_description", jobDescription);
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

  const res = await fetch(`${API_BASE}/api/v1/analyze`, {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  return handleResponse(res);
}

export async function fetchAnalysisHistory() {
  const res = await fetch(`${API_BASE}/api/v1/analyses`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function fetchAnalysisById(analysisId) {
  const res = await fetch(`${API_BASE}/api/v1/analyses/${analysisId}`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export function getAnalysisPdfUrl(analysisId) {
  return `${API_BASE}/api/v1/analyses/${analysisId}/report.pdf`;
}

export async function deleteAnalysisById(analysisId) {
  const res = await fetch(`${API_BASE}/api/v1/analyses/${analysisId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function compareAnalyses(analysisIds) {
  const res = await fetch(`${API_BASE}/api/v1/analyses/compare`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ analysis_ids: analysisIds }),
  });
  return handleResponse(res);
}

export async function fetchResumes() {
  const res = await fetch(`${API_BASE}/api/v1/resumes`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function deleteResumeById(resumeId) {
  const res = await fetch(`${API_BASE}/api/v1/resumes/${resumeId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function fetchJobDescriptions() {
  const res = await fetch(`${API_BASE}/api/v1/job-descriptions`, {
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function createJobDescription({ rawText, jobTitle, companyName }) {
  const res = await fetch(`${API_BASE}/api/v1/job-descriptions`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({
      raw_text: rawText,
      job_title: jobTitle || null,
      company_name: companyName || null,
    }),
  });
  return handleResponse(res);
}

export async function deleteJobDescriptionById(jdId) {
  const res = await fetch(`${API_BASE}/api/v1/job-descriptions/${jdId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function fetchMlEvaluation() {
  const res = await fetch(`${API_BASE}/api/v1/ml/evaluation`);
  return handleResponse(res);
}
