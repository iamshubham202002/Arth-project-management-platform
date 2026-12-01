import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("arth_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const requestUrl = error?.config?.url || "";
    const isAuthEndpoint =
      requestUrl.includes("/auth/login") ||
      requestUrl.includes("/auth/register");

    if (status === 401 && !isAuthEndpoint) {
      localStorage.removeItem("arth_access_token");
      localStorage.removeItem("arth_user");
      window.dispatchEvent(new Event("arth:unauthorized"));
    }

    return Promise.reject(error);
  }
);

export function extractErrorMessage(error, fallback = "Something went wrong") {
  if (!error) return fallback;
  const data = error?.response?.data;
  if (data) {
    if (Array.isArray(data.details) && data.details.length > 0) {
      const first = data.details[0];
      if (first?.field && first?.message) {
        return `${data.message}: ${first.field} — ${first.message}`;
      }
    }
    if (data.details?.missing_requirements?.length) {
      return `${data.message} (Missing: ${data.details.missing_requirements.join(", ")})`;
    }
    if (typeof data.message === "string" && data.message.trim()) {
      return data.message;
    }
  }
  if (error.code === "ERR_NETWORK") {
    return "Network error: unable to reach the API server. Please ensure the backend is running.";
  }
  return error?.message || fallback;
}

export default api;
