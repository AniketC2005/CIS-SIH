import axios from "axios";
import type {
  ActivityLog,
  AlgoDistributionPoint,
  ChartDataPoint,
  DashboardStats,
  FileRecord,
  FileVerificationReport,
  HMACResult,
  HashResult,
  User,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";

export const apiClient = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("securevault_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      const path = window.location.pathname;
      if (!path.startsWith("/auth")) {
        localStorage.removeItem("securevault_token");
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  register: async (username: string, email: string, password: string) => {
    const { data } = await apiClient.post<{ success: boolean; user: User; message: string }>(
      "/api/auth/register",
      { username, email, password }
    );
    return data;
  },
  login: async (identifier: string, password: string) => {
    const { data } = await apiClient.post<{ success: boolean; token: string; user: User }>(
      "/api/auth/login",
      { identifier, password }
    );
    return data;
  },
  demoLogin: async () => {
    const { data } = await apiClient.post<{ success: boolean; token: string; user: User }>(
      "/api/auth/demo-login"
    );
    return data;
  },
  logout: async () => {
    const { data } = await apiClient.post<{ success: boolean }>("/api/auth/logout");
    return data;
  },
  me: async () => {
    const { data } = await apiClient.get<{ success: boolean; user: User }>("/api/auth/me");
    return data;
  },
};

export const filesApi = {
  list: async () => {
    const { data } = await apiClient.get<{ success: boolean; files: FileRecord[] }>("/api/files/");
    return data.files;
  },
  upload: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    const { data } = await apiClient.post<{ success: boolean; file: FileRecord; message: string }>(
      "/api/files/upload",
      form,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    return data;
  },
  verify: async (fileId: number) => {
    const { data } = await apiClient.get<FileVerificationReport>(`/api/files/${fileId}/verify`);
    return data;
  },
  download: async (fileId: number, originalName: string) => {
    const response = await apiClient.get(`/api/files/${fileId}/download`, {
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", originalName);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    return {
      hmacVerified: response.headers["x-securevault-hmac-verified"] === "true",
      sha256Verified: response.headers["x-securevault-sha256-verified"] === "true",
      sha256: response.headers["x-securevault-sha256"] || "",
    };
  },
  remove: async (fileId: number) => {
    const { data } = await apiClient.delete<{ success: boolean; message: string }>(
      `/api/files/${fileId}`
    );
    return data;
  },
};

export const cryptoApi = {
  hashText: async (text: string, algorithm: string) => {
    const { data } = await apiClient.post<HashResult & { success: boolean }>("/api/crypto/hash", {
      text,
      algorithm,
    });
    return data;
  },
  hashFile: async (file: File) => {
    const form = new FormData();
    form.append("file", file);
    const { data } = await apiClient.post<{
      success: boolean;
      digests: { sha256: string; md5: string; sha1: string };
      security_note: string;
    }>("/api/crypto/hash-file", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  hashPassword: async (password: string, algorithm: string) => {
    const { data } = await apiClient.post<{
      success: boolean;
      algorithm: string;
      hash: string;
      timing_ms: number;
      strength_score: number;
    }>("/api/crypto/hash-password", { password, algorithm });
    return data;
  },
  compareHashes: async (hash1: string, hash2: string) => {
    const { data } = await apiClient.post<{
      success: boolean;
      match: boolean;
      method: string;
      message: string;
    }>("/api/crypto/compare-hashes", { hash1, hash2 });
    return data;
  },
  generateHmac: async (message: string, key?: string) => {
    const { data } = await apiClient.post<HMACResult & { success: boolean }>("/api/crypto/hmac", {
      message,
      key: key || undefined,
    });
    return data;
  },
  verifyHmac: async (message: string, key: string, hmac: string) => {
    const { data } = await apiClient.post<{
      success: boolean;
      valid: boolean;
      algorithm: string;
      message: string;
    }>("/api/crypto/verify-hmac", { message, key, hmac });
    return data;
  },
  generateKey: async (length: number, format: string) => {
    const { data } = await apiClient.post<{
      success: boolean;
      key: string;
      format: string;
      length_bytes: number;
      entropy_bits: number;
    }>("/api/crypto/generate-key", { length, format });
    return data;
  },
};

export const dashboardApi = {
  getStats: async () => {
    const { data } = await apiClient.get<{ success: boolean; stats: DashboardStats }>(
      "/api/dashboard/stats"
    );
    return data.stats;
  },
  getActivity: async () => {
    const { data } = await apiClient.get<{ success: boolean; activity: ActivityLog[] }>(
      "/api/dashboard/activity"
    );
    return data.activity;
  },
  getOperationsChart: async () => {
    const { data } = await apiClient.get<{ success: boolean; data: ChartDataPoint[] }>(
      "/api/dashboard/operations-chart"
    );
    return data.data;
  },
  getAlgorithmDistribution: async () => {
    const { data } = await apiClient.get<{ success: boolean; data: AlgoDistributionPoint[] }>(
      "/api/dashboard/algorithm-distribution"
    );
    return data.data;
  },
};
