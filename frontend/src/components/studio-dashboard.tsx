"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bot, Captions, CheckCircle2, CloudUpload, Download,
  Film, Image, Loader2, Play, RefreshCcw, Scissors,
  Server, Sparkles, Terminal, Wand2, XCircle, Zap,
  type LucideIcon
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useStudioStore } from "@/lib/store";
import type { ClipResult, Job } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

const steps = ["download", "transcribe", "detect", "render", "done"];

const studioNav: [string, LucideIcon][] = [
  ["AI Studio", Sparkles],
  ["Viral Engine", Zap],
  ["Clip Lab", Scissors],
  ["Caption AI", Captions],
  ["Thumbnail AI", Image],
  ["Publishing", CloudUpload],
  ["System", Server],
];

function bestClips(job?: Job): ClipResult[] {
  return (job?.result?.clips ?? [])
    .slice()
    .sort((a, b) => (b.moment_data?.virality_score ?? 0) - (a.moment_data?.virality_score ?? 0));
}

function statusStep(status?: string) {
  const map: Record<string, number> = {
    queued: 0,
    downloading: 0,
    transcribing: 1,
    detecting: 2,
    rendering: 3,
    done: 4,
    failed: -1,
  };
  return map[status ?? ""] ?? -1;
}

export function StudioDashboard() {
  const { jobs, activeJob, logs, setJobs, setActiveJob, pushLog } = useStudioStore();
  const [url, setUrl] = useState("");
  const [hasRights, setHasRights] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const clips = bestClips(activeJob);
  const step = statusStep(activeJob?.status);

  // Check backend health on mount
  useEffect(() => {
    fetch(`${API_URL}/api/health`)
      .then((r) => r.ok ? setBackendOnline(true) : setBackendOnline(false))
      .catch(() => setBackendOnline(false));
  }, []);

  // Load existing jobs on mount
  useEffect(() => {
    fetch(`${API_URL}/api/jobs`)
      .then((r) => r.json())
      .then((data) => {
        if (data.jobs?.length) {
          setJobs(data.jobs);
          setActiveJob(data.jobs[0]);
        }
      })
      .catch(() => {});
  }, []);

  // WebSocket polling for active job
  useEffect(() => {
    if (!activeJob?.id || activeJob.status === "done" || activeJob.status === "failed") return;
    if (wsRef.current) wsRef.current.close();

    const wsUrl = API_URL.replace("https://", "wss://").replace("http://", "ws://");
    const ws = new WebSocket(`${wsUrl}/ws/jobs/${activeJob.id}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "job_update" && data.job) {
          const updatedJob: Job = data.job;
          setActiveJob(updatedJob);
          setJobs(jobs.map((j) => j.id === updatedJob.id ? updatedJob : j));
          if (data.job.message) pushLog(`[${data.job.status}] ${data.job.message}`);
        }
      } catch {}
    };

    ws.onerror = () => pushLog("WebSocket error — falling back to polling");
    ws.onclose = () => {};

    return () => ws.close();
  }, [activeJob?.id, activeJob?.status]);

  async function submitJob(e: React.FormEvent) {
    e.preventDefault();
    if (!url || submitting) return;

    if (!hasRights) {
      pushLog("⚠️ Please confirm you have rights to clip this video.");
      return;
    }

    if (!backendOnline) {
      pushLog("❌ Backend is offline. Check Railway deployment.");
      return;
    }

    setSubmitting(true);
    pushLog(`Submitting job for: ${url}`);

    try {
      const res = await fetch(`${API_URL}/api/process`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, hasRights, language: "" }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Failed to start job");
      }

      const data = await res.json();
      pushLog(`✅ Job #${data.job_id} queued! Processing started...`);

      // Create local job entry while we wait for WS
      const newJob: Job = {
        id: data.job_id,
        url,
        status: "queued",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };
      setJobs([newJob, ...jobs]);
      setActiveJob(newJob);
      setUrl("");
    } catch (err: any) {
      pushLog(`❌ Error: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="grid min-w-0 gap-4">
      {/* Header */}
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">AI Creator Operating System</p>
          <h1 className="text-3xl font-black">AI Studio</h1>
        </div>
        <div className="flex items-center gap-2">
          {backendOnline === null && <Badge className="bg-yellow-500/10 text-yellow-400">Checking backend...</Badge>}
          {backendOnline === true && <Badge className="bg-green-500/10 text-green-400">● Backend Online</Badge>}
          {backendOnline === false && (
            <Badge className="bg-red-500/10 text-red-400">
              ● Backend Offline — Deploy to Railway
            </Badge>
          )}
        </div>
      </header>

      {/* URL Input */}
      <Card className="p-5">
        <form onSubmit={submitJob} className="grid gap-3">
          <div className="flex gap-2">
            <Input
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://youtube.com/watch?v=..."
              className="flex-1"
              disabled={submitting}
            />
            <Button type="submit" disabled={submitting || !url || backendOnline === false}>
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {submitting ? "Processing..." : "Clip It"}
            </Button>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={hasRights}
              onChange={(e) => setHasRights(e.target.checked)}
              className="rounded"
            />
            I own, license, or have permission to clip this video
          </label>
        </form>
      </Card>

      {/* Progress Steps */}
      {activeJob && (
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-bold">
              Job #{activeJob.id} — {activeJob.status}
            </h2>
            {activeJob.status === "done" && <CheckCircle2 className="h-5 w-5 text-green-400" />}
            {activeJob.status === "failed" && <XCircle className="h-5 w-5 text-red-400" />}
            {!["done", "failed"].includes(activeJob.status) && (
              <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
            )}
          </div>

          {/* Progress bar */}
          <div className="w-full bg-white/5 rounded-full h-2 mb-4">
            <div
              className="bg-gradient-to-r from-purple-500 to-cyan-400 h-2 rounded-full transition-all duration-500"
              style={{ width: `${activeJob.status === "done" ? 100 : step >= 0 ? (step / steps.length) * 100 : 0}%` }}
            />
          </div>

          <div className="flex gap-2 flex-wrap">
            {steps.map((s, i) => (
              <Badge
                key={s}
                className={
                  step > i
                    ? "bg-green-500/10 text-green-400"
                    : step === i
                    ? "bg-cyan-500/10 text-cyan-400 animate-pulse"
                    : "bg-white/5 text-slate-500"
                }
              >
                {s}
              </Badge>
            ))}
          </div>

          {activeJob.message && (
            <p className="text-xs text-slate-400 mt-2">{activeJob.message}</p>
          )}
        </Card>
      )}

      {/* Clips Results */}
      {clips.length > 0 && (
        <div className="grid gap-4">
          <h2 className="text-xl font-bold">
            {clips.length} Viral Clips Generated
          </h2>
          <div className="grid gap-4 md:grid-cols-2">
            {clips.map((clip, i) => (
              <Card key={i} className="overflow-hidden">
                {clip.clip_url && (
                  <video
                    src={clip.clip_url.startsWith("http") ? clip.clip_url : `${API_URL}/${clip.clip_url}`}
                    controls
                    className="w-full aspect-[9/16] bg-black object-contain max-h-64"
                  />
                )}
                <div className="p-4 grid gap-2">
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-sm line-clamp-1">
                      {clip.title || clip.moment_data?.title || `Clip ${i + 1}`}
                    </h3>
                    <Badge className="bg-purple-500/10 text-purple-400 shrink-0">
                      {clip.moment_data?.virality_score ?? "—"}/100
                    </Badge>
                  </div>
                  {clip.moment_data?.hook && (
                    <p className="text-xs text-slate-400 line-clamp-2">{clip.moment_data.hook}</p>
                  )}
                  <div className="flex gap-2 mt-1">
                    {clip.clip_url && (
                      <a
                        href={clip.clip_url.startsWith("http") ? clip.clip_url : `${API_URL}/${clip.clip_url}`}
                        download
                        target="_blank"
                        rel="noreferrer"
                      >
                        <Button size="sm" variant="secondary">
                          <Download className="h-3 w-3 mr-1" /> Download
                        </Button>
                      </a>
                    )}
                    {clip.error && (
                      <span className="text-xs text-red-400">{clip.error}</span>
                    )}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Logs Terminal */}
      <Card className="p-4">
        <div className="flex items-center gap-2 mb-2">
          <Terminal className="h-4 w-4 text-slate-400" />
          <span className="text-sm font-bold text-slate-400">Live Logs</span>
        </div>
        <div className="font-mono text-xs text-green-400 space-y-1 bg-black/30 p-3 rounded-xl max-h-40 overflow-y-auto">
          {logs.map((line, i) => (
            <p key={i}>{line}</p>
          ))}
        </div>
      </Card>

      {/* Recent Jobs */}
      {jobs.length > 1 && (
        <Card className="p-4">
          <h2 className="font-bold mb-3">Recent Jobs</h2>
          <div className="grid gap-2">
            {jobs.slice(0, 5).map((job) => (
              <button
                key={job.id}
                onClick={() => setActiveJob(job)}
                className={`text-left p-3 rounded-xl border transition-all text-sm ${
                  activeJob?.id === job.id
                    ? "border-cyan-500/50 bg-cyan-500/5"
                    : "border-white/5 bg-white/[0.02] hover:bg-white/5"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-slate-300">#{job.id} — {job.url}</span>
                  <Badge
                    className={
                      job.status === "done"
                        ? "bg-green-500/10 text-green-400 shrink-0"
                        : job.status === "failed"
                        ? "bg-red-500/10 text-red-400 shrink-0"
                        : "bg-cyan-500/10 text-cyan-400 shrink-0"
                    }
                  >
                    {job.status}
                  </Badge>
                </div>
              </button>
            ))}
          </div>
        </Card>
      )}
    </section>
  );
}
