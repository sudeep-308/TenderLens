const API_BASE = import.meta.env.VITE_API_URL || "/api";

const TOKEN_KEY = "tenderlens_token";
const USER_KEY = "tenderlens_user";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredSession(token, user) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  }
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
}

export function clearStoredSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/pdf")) {
    if (!response.ok) {
      throw new Error(`Failed to download PDF (${response.status})`);
    }
    return response.blob();
  }

  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail =
      typeof data === "object" && data !== null
        ? data.detail || JSON.stringify(data)
        : data || `Request failed with status ${response.status}`;
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const api = {
  // Health
  health: () => request("/health"),

  // Auth & RBAC
  register: (payload) =>
    request("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    request("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/auth/me"),
  listUsers: () => request("/auth/users"),
  updateUserRole: (userId, payload) =>
    request(`/auth/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  // Dashboard
  dashboardOverview: () => request("/dashboard/overview"),

  // Companies (Digital Twin)
  listCompanies: (q = "") =>
    request(`/companies/${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getCompany: (id) => request(`/companies/${id}`),
  createCompany: (payload) =>
    request("/companies/", { method: "POST", body: JSON.stringify(payload) }),
  updateCompany: (id, payload) =>
    request(`/companies/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteCompany: (id) => request(`/companies/${id}`, { method: "DELETE" }),
  addCertification: (companyId, payload) =>
    request(`/companies/${companyId}/certifications`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteCertification: (companyId, certId) =>
    request(`/companies/${companyId}/certifications/${certId}`, { method: "DELETE" }),
  addProject: (companyId, payload) =>
    request(`/companies/${companyId}/projects`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteProject: (companyId, projectId) =>
    request(`/companies/${companyId}/projects/${projectId}`, { method: "DELETE" }),
  addResource: (companyId, payload) =>
    request(`/companies/${companyId}/resources`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteResource: (companyId, resourceId) =>
    request(`/companies/${companyId}/resources/${resourceId}`, { method: "DELETE" }),
  addPastTender: (companyId, payload) =>
    request(`/companies/${companyId}/past-tenders`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deletePastTender: (companyId, outcomeId) =>
    request(`/companies/${companyId}/past-tenders/${outcomeId}`, { method: "DELETE" }),

  // Tenders
  listTenders: () => request("/tenders/?limit=100"),
  getTender: (id) => request(`/tenders/${id}`),
  getTenderRequirements: (id, category = "", mandatory = "") => {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (mandatory !== "") params.set("mandatory", mandatory);
    const qs = params.toString();
    return request(`/tenders/${id}/requirements${qs ? `?${qs}` : ""}`);
  },
  uploadTender: (formData) =>
    request("/tenders/upload", { method: "POST", body: formData }),
  reprocessTender: (id) => request(`/tenders/${id}/reprocess`, { method: "POST" }),
  deleteTender: (id) => request(`/tenders/${id}`, { method: "DELETE" }),

  // Decision Intelligence & PDF Reports
  runDecision: (tenderId, companyId) =>
    request("/analysis/decision", {
      method: "POST",
      body: JSON.stringify({ tender_id: Number(tenderId), company_id: Number(companyId) }),
    }),
  getHistory: (tenderId = "", companyId = "") => {
    const params = new URLSearchParams();
    if (tenderId) params.set("tender_id", tenderId);
    if (companyId) params.set("company_id", companyId);
    const qs = params.toString();
    return request(`/analysis/history${qs ? `?${qs}` : ""}`);
  },
  getHistoryDetail: (analysisId) => request(`/analysis/history/${analysisId}`),
  downloadReportPdf: async (analysisId, filename = `TenderLens_Decision_Report_${analysisId}.pdf`) => {
    const blob = await request(`/analysis/reports/${analysisId}/download`);
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
