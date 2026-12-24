import axios, { AxiosError, AxiosInstance, AxiosRequestConfig } from "axios";
import { ApiErrorPayload, ApiResponse, PaginatedResponse } from "@/types/api.types";
import { AppApiError } from "./errors";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/ip-dca";

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
  timeout: 60_000,
});

// Clean undefined/null query params before sending
apiClient.interceptors.request.use((config) => {
  if (config.params && typeof config.params === "object") {
    const cleanedParams: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(config.params)) {
      if (value !== undefined && value !== null && value !== "") {
        cleanedParams[key] = value;
      }
    }
    config.params = cleanedParams;
  }
  return config;
});

// Standardize all HTTP & Business errors into AppApiError
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorPayload>) => {
    if (error.code === "ECONNABORTED") {
      return Promise.reject(
        new AppApiError("Request timed out while waiting for backend.", 408, "TIMEOUT_ERROR")
      );
    }

    if (!error.response) {
      return Promise.reject(
        new AppApiError(
          "Unable to connect to IP-DCA Backend API. Check server availability.",
          0,
          "NETWORK_ERROR"
        )
      );
    }

    const status = error.response.status;
    const payload = error.response.data;

    const code = payload?.error?.code || `HTTP_${status}`;
    const details = payload?.error?.details || [];
    const message =
      payload?.message ||
      error.message ||
      `Request failed with status code ${status}`;

    return Promise.reject(new AppApiError(message, status, code, details));
  }
);

/**
 * Typed HTTP wrappers extracting ApiResponse<T>.data cleanly
 */
export const http = {
  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const res = await apiClient.get<ApiResponse<T>>(url, config);
    return res.data.data;
  },

  async getPaginated<T>(
    url: string,
    config?: AxiosRequestConfig
  ): Promise<PaginatedResponse<T>> {
    const res = await apiClient.get<PaginatedResponse<T>>(url, config);
    return res.data;
  },

  async post<T, D = unknown>(
    url: string,
    body?: D,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const res = await apiClient.post<ApiResponse<T>>(url, body, config);
    return res.data.data;
  },

  async put<T, D = unknown>(
    url: string,
    body?: D,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const res = await apiClient.put<ApiResponse<T>>(url, body, config);
    return res.data.data;
  },

  async patch<T, D = unknown>(
    url: string,
    body?: D,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const res = await apiClient.patch<ApiResponse<T>>(url, body, config);
    return res.data.data;
  },

  async delete(url: string, config?: AxiosRequestConfig): Promise<void> {
    await apiClient.delete(url, config);
  },
};