import type { Job } from "@/lib/types";

const LOCAL_API_URL = "http://127.0.0.1:8000";
const DEFAULT_API_URL = normalizeApiUrl(process.env.NEXT_PUBLIC_API_URL ?? LOCAL_API_URL);
const DEFAULT_WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "";

function normalizeApiUrl(url: string) {
  return url.trim().replace(/\/+$/, "").replace(/\/api$/, "");
}

export function getApiUrl() {
  if (typeof window !== "undefined") {
    return normalizeApiUrl(window.localStorage.getItem("ai-shorts-api-url") || DEFAULT_API_URL);
  }
  return DEFAULT_API_URL;
}

export function setApiUrlOverride(url: string) {
  if (typeof window !== "undefined") {
    if (url) window.localStorage.setItem("ai-shorts-api-url", normalizeApiUrl(url));
    else window.localStorage.removeItem("ai-shorts-api-url");
  }
}

function getWsUrl() {
  if (DEFAULT_WS_URL) return DEFAULT_WS_URL;
  const apiUrl = getApiUrl();
  if (!apiUrl) return "";
  return apiUrl.replace(/^https:/, "wss:").replace(/^http:/, "ws:");
}

export function resolveApiAssetUrl(path?: string) {
  if (!path) return "";
  if (/^https?:\/\//.test(path)) return path;
  if (!path.startsWith("/")) return path;
  return `${getApiUrl()}${path}`;
}

export async function fetchHealth(): Promise<boolean> {
  try {
    const apiUrl = getApiUrl();
    if (!apiUrl) return false;
    const response = await fetch(`${apiUrl}/api/health`, { cache: "no-store" });
    return response.ok;
  } catch {
    return false;
  }
}

export async function fetchJobs(): Promise<Job[]> {
  try {
    const apiUrl = getApiUrl();
    if (!apiUrl) return [];
    const response = await fetch(`${apiUrl}/api/jobs`, { cache: "no-store" });
    if (!response.ok) return [];
    const data = await response.json();
    return data.jobs ?? [];
  } catch {
    return [];
  }
}

export async function createJob(url: string, hasRights: boolean): Promise<{ job_id?: number; error?: string }> {
  try {
    const apiUrl = getApiUrl();
    if (!apiUrl) return { error: "Backend URL is not configured." };
    const response = await fetch(`${apiUrl}/api/process`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, hasRights })
    });
    const data = await response.json();
    if (!response.ok) {
      return { error: data.detail ?? data.error ?? "Job creation failed." };
    }
    return data;
  } catch {
    return { error: `Backend API is not reachable at ${getApiUrl() || "the configured URL"}` };
  }
}

export function jobSocketUrl(jobId: number) {
  return `${getWsUrl()}/ws/jobs/${jobId}`;
}
