"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Bot,
  Captions,
  CheckCircle2,
  CloudUpload,
  Film,
  Image,
  Loader2,
  Play,
  RefreshCcw,
  Scissors,
  Server,
  Sparkles,
  Terminal,
  Wand2,
  XCircle,
  Zap,
  type LucideIcon
} from "lucide-react";
import { AuthPanel } from "@/components/auth-panel";
import { GenerationPanel } from "@/components/generation-panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { createJob, fetchHealth, fetchJobs, getApiUrl, jobSocketUrl, resolveApiAssetUrl, setApiUrlOverride } from "@/lib/api";
import { useStudioStore } from "@/lib/store";
import type { ClipResult, Job } from "@/lib/types";

const steps = ["download", "transcribe", "detect", "edit", "render", "upload"];
const studioNav: [string, LucideIcon][] = [
  ["AI Studio", Sparkles],
  ["Viral Engine", Zap],
  ["Clip Lab", Scissors],
  ["Caption AI", Captions],
  ["Thumbnail AI", Image],
  ["Publishing", CloudUpload],
  ["System", Server]
];

function bestClips(job?: Job): ClipResult[] {
  return (job?.result?.clips ?? []).slice().sort((a, b) => (b.moment_data?.virality_score ?? 0) - (a.moment_data?.virality_score ?? 0));
}

function statusStep(status?: string) {
  const map: Record<string, number> = {
    queued: 0,
    downloading: 0,
    transcribing: 1,
    detecting: 2,
    analyzing: 2,
    editing: 3,
    rendering: 4,
    uploading: 5,
    done: 6,
    completed: 6
  };
  return map[status ?? ""] ?? -1;
}

export function StudioDashboard() {
  const { jobs, activeJob, logs, setJobs, setActiveJob, pushLog } = useStudioStore();
  const [url, setUrl] = useState("");
  const [hasRights, setHasRights] = useState(false);
  const [backendUrl, setBackendUrl] = useState("");
  const [backendOnline, setBackendOnline] = useState(false);
  const [checking, setChecking] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [task, setTask] = useState("");
  const [taskResult, setTaskResult] = useState("");
  const clips = bestClips(activeJob);
  const step = statusStep(activeJob?.status);

  const metrics = useMemo(() => {
    const allClips = jobs.flatMap((job) => job.result?.clips ?? []);
    const scores = allClips.map((clip) => clip.moment_data?.virality_score ?? 0).filter(Boolean);
    return {
      jobs: jobs.length,
      clips: allClips.length,
      score: scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : null,
      completed: jobs.filter((job) => job.status === "completed").length
    };
  }, [jobs]);

  async function refresh() {
    setChecking(true);
    const online = await fetchHealth();
    setBackendOnline(online);
    const items = online ? await fetchJobs() : [];
    setJobs(items);
    setActiveJob(items[0]);
    pushLog(online ? "Backend connected. Jobs synced." : "No backend connected. Start FastAPI locally or enter another backend URL.");
    setChecking(false);
  }

  useEffect(() => {
    setBackendUrl(getApiUrl());
    refresh();
  }, []);

  useEffect(() => {
    if (!activeJob?.id || !backendOnline) return;
    const socket = new WebSocket(jobSocketUrl(activeJob.id));
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data) as { job?: Job };
      if (!payload.job) return;
      setActiveJob(payload.job);
      pushLog(payload.job.message ?? `Job ${payload.job.status}`);
      fetchJobs().then(setJobs);
    };
    socket.onerror = () => pushLog("Realtime socket disconnected. Falling back to manual refresh.");
    return () => socket.close();
  }, [activeJob?.id, backendOnline, pushLog, setActiveJob, setJobs]);

  async function saveBackend() {
    setApiUrlOverride(backendUrl.trim());
    await refresh();
  }

  async function submitJob(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!backendOnline) {
      pushLog("Connect a running backend before creating clips.");
      return;
    }
    setSubmitting(true);
    const result = await createJob(url, hasRights);
    if (result.error || !result.job_id) {
      pushLog(result.error ?? "Job creation failed.");
      setSubmitting(false);
      return;
    }
    pushLog(`Job ${result.job_id} queued.`);
    await refresh();
    setSubmitting(false);
  }

  async function runAgentTask() {
    if (!task.trim()) return;
    setTaskResult("Thinking...");
    const response = await fetch("/api/ai/task", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task })
    });
    const data = await response.json();
    setTaskResult(data.result ?? data.error ?? "No result returned.");
  }

  return (
    <main className="min-h-screen bg-[#050816] text-white">
      <div className="mx-auto grid w-full max-w-[1600px] gap-4 p-4 lg:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="glass sticky top-4 hidden h-[calc(100vh-2rem)] rounded-2xl p-5 lg:block">
          <a href="/" className="flex items-center gap-3 text-xl font-black">
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br from-cyan to-purple"><Sparkles className="h-5 w-5" /></span>
            AI Shorts Clipper
          </a>
          <Button className="mt-6 w-full" onClick={() => document.querySelector<HTMLInputElement>("#source-url")?.focus()}>Create New</Button>
          <nav className="mt-8 grid gap-2 text-sm">
            {studioNav.map(([label, Icon]) => (
              <a key={String(label)} href="#" className="flex h-11 items-center gap-3 rounded-xl px-3 text-slate-300 hover:bg-white/[0.06] hover:text-white">
                <Icon className="h-4 w-4" /> {label}
              </a>
            ))}
          </nav>
        </aside>

        <section className="grid min-w-0 gap-4">
          <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
            <div>
              <p className="text-sm text-slate-400">Creator Operating System</p>
              <h1 className="text-3xl font-black">AI Studio</h1>
            </div>
            <div className="flex items-center gap-2">
              <Badge className={backendOnline ? "text-green-300" : "text-amber-300"}>{backendOnline ? "Backend Online" : "Backend Required"}</Badge>
              <Button variant="secondary" onClick={refresh} disabled={checking}>{checking ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCcw className="h-4 w-4" />} Refresh</Button>
            </div>
          </header>

          <section className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_390px]">
            <div className="grid gap-4">
              <Card className="p-5">
                <div className="grid gap-4 md:grid-cols-4">
                  <Metric label="Jobs" value={metrics.jobs} helper={`${metrics.completed} completed`} />
                  <Metric label="Clips" value={metrics.clips} helper="real rendered clips" />
                  <Metric label="Avg Score" value={metrics.score ?? "—"} helper={metrics.score ? "from detector" : "run a job"} />
                  <Metric label="Status" value={backendOnline ? "Live" : "Setup"} helper="FastAPI bridge" />
                </div>
              </Card>

              <Card className="overflow-hidden p-5">
                <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_390px]">
                  <VideoPanel activeJob={activeJob} />
                  <div className="grid content-start gap-4">
                    <BackendSetup backendUrl={backendUrl} setBackendUrl={setBackendUrl} saveBackend={saveBackend} online={backendOnline} />
                    <form onSubmit={submitJob} className="grid gap-3">
                      <Input id="source-url" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="Licensed YouTube URL" />
                      <label className="flex items-center gap-2 text-xs text-slate-400">
                        <input checked={hasRights} onChange={(event) => setHasRights(event.target.checked)} type="checkbox" className="accent-purple" />
                        I own, license, or have permission to process this video.
                      </label>
                      <Button disabled={!backendOnline || submitting || !url || !hasRights}>{submitting ? "Creating..." : "Create Real Shorts Job"}</Button>
                    </form>
                  </div>
                </div>
              </Card>

              <Card className="p-5">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-xl font-bold">Processing Pipeline</h2>
                  <Badge>{activeJob?.status ?? "No job"}</Badge>
                </div>
                <div className="grid gap-3 md:grid-cols-6">
                  {steps.map((name, index) => (
                    <div key={name} className={`rounded-xl border p-4 text-center ${index < step ? "border-green-400/40 bg-green-400/10" : index === step ? "border-cyan/50 bg-cyan/10" : "border-white/10 bg-white/[0.03]"}`}>
                      <div className="mx-auto mb-3 grid h-10 w-10 place-items-center rounded-full border border-current text-cyan">{index < step ? <CheckCircle2 className="h-5 w-5" /> : index + 1}</div>
                      <p className="text-xs font-semibold capitalize">{name}</p>
                    </div>
                  ))}
                </div>
              </Card>

              <Card className="p-5">
                <h2 className="mb-4 text-xl font-bold">Real Clips</h2>
                {clips.length ? (
                  <div className="grid gap-3 md:grid-cols-3">
                    {clips.map((clip) => <ClipCard key={`${clip.clip_path}-${clip.moment_data.start_time}`} clip={clip} />)}
                  </div>
                ) : (
                  <EmptyState icon={Film} title="No clips yet" copy="Run a real backend job. Rendered clips and viral scores will appear here." />
                )}
              </Card>
            </div>

            <aside className="grid content-start gap-4">
              <Card className="p-5">
                <h2 className="mb-3 text-xl font-bold">AI Coding / Task Agent</h2>
                <p className="mb-3 text-sm text-slate-400">Uses the server NVIDIA provider when `NVIDIA_API_KEY` is configured in `.env.local` or your deployment environment.</p>
                <textarea value={task} onChange={(event) => setTask(event.target.value)} className="min-h-28 w-full rounded-xl border border-white/10 bg-black/30 p-3 text-sm outline-none focus:border-cyan/60" placeholder="Break this task into steps, write code, plan a real-world workflow..." />
                <Button className="mt-3 w-full" onClick={runAgentTask}>Run Agent</Button>
                {taskResult && <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap rounded-xl border border-white/10 bg-black/40 p-3 text-xs text-green-300">{taskResult}</pre>}
              </Card>
              <TerminalPanel logs={logs} />
              <GenerationPanel />
              <AuthPanel />
            </aside>
          </section>
        </section>
      </div>
    </main>
  );
}

function Metric({ label, value, helper }: { label: string; value: string | number; helper: string }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.04] p-4">
      <p className="text-xs text-slate-400">{label}</p>
      <strong className="mt-2 block text-3xl">{value}</strong>
      <span className="text-xs text-green-300">{helper}</span>
    </div>
  );
}

function BackendSetup({ backendUrl, setBackendUrl, saveBackend, online }: { backendUrl: string; setBackendUrl: (value: string) => void; saveBackend: () => void; online: boolean }) {
  return (
    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
      <div className="mb-3 flex items-center gap-2">
        {online ? <CheckCircle2 className="h-4 w-4 text-green-300" /> : <XCircle className="h-4 w-4 text-amber-300" />}
        <strong>Backend Bridge</strong>
      </div>
      <Input value={backendUrl} onChange={(event) => setBackendUrl(event.target.value)} placeholder="http://127.0.0.1:8000" />
      <Button className="mt-3 w-full" variant="secondary" onClick={saveBackend}>Connect Backend</Button>
    </div>
  );
}

function VideoPanel({ activeJob }: { activeJob?: Job }) {
  return (
    <div className="relative min-h-[360px] overflow-hidden rounded-2xl border border-white/10 bg-slate-950">
      <div className="absolute inset-0 bg-[linear-gradient(115deg,#071421,#0B1020_55%,#02030A)]" />
      <div className="absolute inset-x-5 bottom-5 grid grid-cols-[24px_1fr_80px] items-center gap-3 text-xs text-white">
        <Play className="h-5 w-5" />
        <div className="h-1.5 rounded-full bg-white/20"><div className="h-full w-2/3 rounded-full bg-gradient-to-r from-cyan to-purple" /></div>
        <span>{activeJob?.status ?? "ready"}</span>
      </div>
      <div className="absolute left-5 top-5 max-w-[70%]">
        <Badge>Source Video</Badge>
        <h2 className="mt-3 text-2xl font-black">{activeJob?.result?.original_video?.title ?? "No source loaded"}</h2>
        <p className="mt-2 text-sm text-slate-400">{activeJob?.result?.original_video?.channel ?? "Connect backend and submit a URL."}</p>
      </div>
    </div>
  );
}

function ClipCard({ clip }: { clip: ClipResult }) {
  const clipHref = resolveApiAssetUrl(clip.clip_url);
  const thumbnailHref = resolveApiAssetUrl(clip.thumbnail_url);

  return (
    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
      <div className="flex items-center justify-between">
        <strong className="text-2xl text-cyan">{clip.moment_data.virality_score}</strong>
        <Badge>{clip.upload_status ?? "local"}</Badge>
      </div>
      <h3 className="mt-3 font-bold">{clip.title || clip.moment_data.title}</h3>
      <p className="mt-2 text-sm text-slate-400">{clip.moment_data.hook || clip.moment_data.reason}</p>
      {thumbnailHref ? (
        <a href={clipHref || thumbnailHref} target="_blank" rel="noreferrer" className="mt-3 block overflow-hidden rounded-xl border border-white/10">
          <img src={thumbnailHref} alt={clip.title || clip.moment_data.title} className="aspect-[9/16] w-full object-cover" />
        </a>
      ) : null}
      {clip.clip_path && <code className="mt-3 block truncate rounded-lg bg-white/[0.06] p-2 text-xs text-slate-300">{clip.clip_path}</code>}
      {clip.duration ? <p className="mt-2 text-xs text-slate-500">{clip.duration}s clip{clip.file_size_mb ? ` • ${clip.file_size_mb} MB` : ""}</p> : null}
      <div className="mt-3 flex gap-2">
        {clipHref ? (
          <a href={clipHref} target="_blank" rel="noreferrer" className="inline-flex rounded-lg bg-cyan px-3 py-2 text-xs font-semibold text-slate-950">
            Open Clip
          </a>
        ) : null}
        {clip.youtube_url ? (
          <a href={clip.youtube_url} target="_blank" rel="noreferrer" className="inline-flex rounded-lg border border-white/10 px-3 py-2 text-xs font-semibold text-white">
            YouTube
          </a>
        ) : null}
      </div>
    </div>
  );
}

function TerminalPanel({ logs }: { logs: string[] }) {
  return (
    <Card className="p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-xl font-bold">AI Terminal</h2>
        <Terminal className="h-5 w-5 text-cyan" />
      </div>
      <div className="rounded-xl border border-white/10 bg-black/40 p-4 font-mono text-xs leading-6 text-green-300">
        {logs.map((line, index) => <p key={`${line}-${index}`}>&gt; {line}</p>)}
      </div>
    </Card>
  );
}

function EmptyState({ icon: Icon, title, copy }: { icon: LucideIcon; title: string; copy: string }) {
  return (
    <div className="grid place-items-center rounded-xl border border-dashed border-white/15 bg-black/20 p-10 text-center">
      <Icon className="mb-3 h-8 w-8 text-cyan" />
      <h3 className="font-bold">{title}</h3>
      <p className="mt-2 max-w-md text-sm text-slate-400">{copy}</p>
    </div>
  );
}
