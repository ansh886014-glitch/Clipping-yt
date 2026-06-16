import type { Job } from "@/lib/types";

const LOCAL_API_URL = "https://ansh9891-ai-shorts-clipper-api.hf.space";
const DEFAULT_API_URL = normalizeApiUrl(process.env.NEXT_PUBLIC_API_URL || LOCAL_API_URL);
const DEFAULT_WS_URL = process.env.NEXT_PUBLIC_WS_URL || "";

function normalizeApiUrl(url: string) {
  return url.trim().replace(/\/+$/, "").replace(/\/api$/, "");
}

export function getApiUrl() {
  if (typeof window !== "undefined") {
    const stored = window.localStorage.getItem("ai-shorts-api-url");
    if (stored && !stored.includes("127.0.0.1") && !stored.includes("localhost")) {
      return normalizeApiUrl(stored);
    }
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
    const response = await fetch(`${apiUrl}/api/health`, { 
      cache: "no-store",
      headers: { "X-API-Key": process.env.NEXT_PUBLIC_API_KEY || "supersecret123" }
    });
    return response.ok;
  } catch {
    return false;
  }
}

export async function fetchJobs(): Promise<Job[]> {
  try {
    const apiUrl = getApiUrl();
    if (!apiUrl) return [];
    const response = await fetch(`${apiUrl}/api/jobs`, { 
      cache: "no-store",
      headers: { "X-API-Key": process.env.NEXT_PUBLIC_API_KEY || "supersecret123" }
    });
    if (!response.ok) return [];
    const data = await response.json();
    return data.jobs ?? [];
  } catch {
    return [];
  }
}

export async function createJob(url: string, hasRights: boolean, language: string = ""): Promise<{ job_id?: number; error?: string }> {
  try {
    const apiUrl = getApiUrl();
    if (!apiUrl) return { error: "Backend URL is not configured." };
    const response = await fetch(`${apiUrl}/api/process`, {
      method: "POST",
      headers: { 
        "Content-Type": "application/json",
        "X-API-Key": process.env.NEXT_PUBLIC_API_KEY || "supersecret123"
      },
      body: JSON.stringify({ url, hasRights, language })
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

export async function fetchLanguages(apiUrl: string): Promise<Record<string, string>> {
  try {
    const res = await fetch(`${apiUrl}/api/languages`, {
      headers: { "X-API-Key": process.env.NEXT_PUBLIC_API_KEY || "supersecret123" }
    });
    if (!res.ok) return { "": "Auto-detect", "en": "English", "hi": "Hindi", "es": "Spanish" };
    const data = await res.json();
    return data.languages || {};
  } catch {
    return { "": "Auto-detect", "en": "English", "hi": "Hindi", "es": "Spanish" };
  }
}
