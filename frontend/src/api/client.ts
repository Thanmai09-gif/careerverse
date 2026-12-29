import axios from "axios";

export const TOKEN_STORAGE_KEY = "careerverse_access_token";

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1",
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Automatically attach JWT Bearer token on every authenticated request.
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/** Extract a readable error message from FastAPI/Axios errors. */
export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg ?? JSON.stringify(item)).join("; ");
    }
    if (!err.response) {
      return "Unable to reach the server right now. Please try again in a moment.";
    }
    return `Request failed with status ${err.response.status}`;
  }
  return "An unexpected error occurred.";
}
