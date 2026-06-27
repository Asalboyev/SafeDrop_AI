const API_BASE = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data.detail || "Server xatosi");
  }

  return data;
}

export const api = {
  base: API_BASE,

  health() {
    return request("/health");
  },

  loginOperator(username, password) {
    return request("/auth/operator-login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },

  getAlerts() {
    return request("/alerts");
  },

  createDemoAlert() {
    return request("/alerts/demo", {
      method: "POST",
    });
  },

  updateAlertStatus(alertId, status, reviewNote = "", reviewedBy = "admin") {
    return request(`/alerts/${alertId}/status`, {
      method: "PATCH",
      body: JSON.stringify({
        status,
        reviewed_by: reviewedBy,
        review_note: reviewNote,
      }),
    });
  },

  getFaceIdRecords(source = "all") {
    return request(`/faceid/records?source=${source}`);
  },

  createFaceIdRecord(payload) {
    return request("/faceid/records", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getLatestFaceMatch() {
    return request("/face-match/latest");
  },

  getFaceMatchForAlert(alertId) {
    return request(`/face-match/alerts/${alertId}`);
  },
};