"use client";

import { useState } from "react";
import { Image, Video } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { generateImageWithPuter, generateVideoWithPuter } from "@/lib/generation";

export function GenerationPanel() {
  const [prompt, setPrompt] = useState("cinematic YouTube Shorts thumbnail, shocked creator, neon rain");
  const [status, setStatus] = useState("Ready");
  const [assetUrl, setAssetUrl] = useState("");

  async function run(kind: "image" | "video") {
    setStatus(`Generating ${kind}...`);
    try {
      await ensurePuter();
      const result = kind === "image" ? await generateImageWithPuter(prompt) : await generateVideoWithPuter(prompt);
      setAssetUrl(result);
      setStatus(`${kind} generated`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Generation failed");
    }
  }

  return (
    <Card className="p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-xl font-bold">Open Model Generator</h2>
        <Badge className="text-cyan">{status}</Badge>
      </div>
      <div className="grid gap-3">
        <Input value={prompt} onChange={(event) => setPrompt(event.target.value)} />
        <div className="grid grid-cols-2 gap-3">
          <Button type="button" variant="secondary" onClick={() => run("image")}><Image className="h-4 w-4" /> Image</Button>
          <Button type="button" variant="secondary" onClick={() => run("video")}><Video className="h-4 w-4" /> Video</Button>
        </div>
        {assetUrl ? (
          <a className="truncate rounded-xl border border-white/10 bg-black/30 p-3 text-xs text-cyan" href={assetUrl} target="_blank">
            {assetUrl}
          </a>
        ) : (
          <p className="text-xs leading-5 text-slate-400">Uses Puter.js if available in the browser session. NVIDIA/OpenAI-compatible generation can be added behind the same panel later.</p>
        )}
      </div>
    </Card>
  );
}

function ensurePuter() {
  if (typeof window === "undefined") return Promise.resolve();
  if (window.puter?.ai) return Promise.resolve();
  return new Promise<void>((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>('script[data-puter="true"]');
    if (existing) {
      existing.addEventListener("load", () => resolve(), { once: true });
      existing.addEventListener("error", () => reject(new Error("Puter.js failed to load.")), { once: true });
      return;
    }
    const script = document.createElement("script");
    script.src = "https://js.puter.com/v2/";
    script.async = true;
    script.dataset.puter = "true";
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Puter.js failed to load."));
    document.head.appendChild(script);
  });
}
