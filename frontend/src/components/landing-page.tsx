"use client";

import type React from "react";
import { ArrowRight, Captions, Clapperboard, CloudUpload, Image, Play, Sparkles, Wand2, Zap } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Waveform } from "@/components/waveform";

type Feature = [string, React.ComponentType<{ className?: string }>, string];

const features: Feature[] = [
  ["AI clipping", Clapperboard, "Finds the moments people actually finish and share."],
  ["Auto captions", Captions, "Kinetic subtitles styled for retention and readability."],
  ["Viral detection", Zap, "Scores hooks, emotional peaks, pacing, and payoff clarity."],
  ["Auto uploads", CloudUpload, "Schedules approved clips with title and description variants."],
  ["AI editing", Wand2, "Auto-cut, silence removal, zooms, reframing, and cleanup."],
  ["AI thumbnails", Image, "Generates thumbnail directions for every shortlisted moment."]
];

export function LandingPage({ onEnter }: { onEnter: () => void }) {
  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="noise" />
      <section className="relative z-10 mx-auto flex min-h-screen w-full max-w-7xl flex-col px-6 py-6">
        <header className="flex items-center justify-between">
          <div className="flex items-center gap-3 text-lg font-black">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-cyan to-purple overflow-hidden">
              <img src="/logo.png" alt="Logo" className="h-full w-full object-cover" />
            </span>
            AI Shorts Clipper
          </div>
          <nav className="hidden items-center gap-7 text-sm text-slate-300 md:flex">
            <a href="#features">Features</a>
            <a href="#preview">Dashboard</a>
            <a href="#pricing">Pricing</a>
          </nav>
          <Button variant="secondary" onClick={onEnter}>Open Studio</Button>
        </header>

        <div className="grid flex-1 items-center gap-12 py-16 lg:grid-cols-[1fr_0.92fr]">
          <div>
            <Badge className="mb-6 border-cyan/30 bg-cyan/10 text-cyan">Agentic creator operating system</Badge>
            <h1 className="max-w-5xl font-display text-6xl font-black leading-[0.9] tracking-tight text-white md:text-8xl">
              Turn Any Video Into <span className="cyan-text">Viral Shorts</span> Automatically
            </h1>
            <p className="mt-7 max-w-2xl text-lg leading-8 text-slate-300">
              Download, transcribe, detect viral hooks, edit vertical clips, caption, package, and publish through autonomous AI agents built for modern creators.
            </p>
            <div className="mt-9 flex flex-wrap gap-4">
              <Button onClick={onEnter}>
                Launch AI Studio <ArrowRight className="h-4 w-4" />
              </Button>
              <Button variant="secondary" asChild>
                <a href="#preview"><Play className="h-4 w-4" /> Watch workflow</a>
              </Button>
            </div>
          </div>

          <div
            id="preview"
            className="relative h-[620px] overflow-hidden rounded-[2rem] border border-white/10 bg-[radial-gradient(circle_at_50%_35%,rgba(0,229,255,0.16),transparent_32%),radial-gradient(circle_at_70%_20%,rgba(124,58,237,0.26),transparent_28%)]"
          >
            <Card className="absolute inset-x-0 bottom-8 overflow-hidden p-5">
              <div className="mb-5 flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase text-slate-400">Live viral engine</p>
                  <h2 className="text-2xl font-bold">Cinematic Vlog Breakdown</h2>
                </div>
                <Badge className="border-cyan/30 bg-cyan/10 text-cyan">Preview</Badge>
              </div>
              <div className="grid gap-5 md:grid-cols-[1fr_180px]">
                <div className="rounded-2xl border border-white/10 bg-black/40 p-4">
                  <Waveform bars={96} />
                  <div className="mt-4 grid grid-cols-4 gap-3">
                    {["Download", "Whisper", "Viral Agent", "Render"].map((step) => (
                      <div key={step} className="rounded-xl border border-white/10 bg-white/[0.04] p-3 text-xs text-slate-300">
                        <span className="mb-2 block h-2 w-2 rounded-full bg-cyan shadow-cyan" />
                        {step}
                      </div>
                    ))}
                  </div>
                </div>
                <div className="aspect-[9/16] rounded-[1.4rem] border border-white/15 bg-gradient-to-b from-slate-800 via-slate-950 to-black p-4 shadow-glow">
                  <div className="flex h-full flex-col justify-end rounded-2xl bg-[radial-gradient(circle_at_50%_28%,rgba(255,255,255,0.22),transparent_20%),linear-gradient(180deg,transparent,rgba(0,0,0,0.84))] p-4">
                    <p className="text-center text-2xl font-black leading-none">THIS CHANGED <span className="text-yellow-300">EVERYTHING</span></p>
                    <div className="mt-4 h-1 rounded-full bg-white/20"><div className="h-full w-[82%] rounded-full bg-gradient-to-r from-cyan to-purple" /></div>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </section>

      <section id="features" className="relative z-10 mx-auto grid max-w-7xl gap-4 px-6 pb-24 md:grid-cols-3">
        {features.map(([title, Icon, copy]) => (
          <Card key={String(title)} className="group p-6 transition hover:-translate-y-1 hover:border-cyan/35">
            <Icon className="mb-5 h-7 w-7 text-cyan" />
            <h3 className="text-lg font-bold text-white">{title}</h3>
            <p className="mt-3 text-sm leading-6 text-slate-400">{copy}</p>
          </Card>
        ))}
      </section>

      <section id="pricing" className="relative z-10 mx-auto grid max-w-7xl gap-5 px-6 pb-24 md:grid-cols-3">
        {["Starter", "Creator Pro", "Studio"].map((tier, index) => (
          <Card key={tier} className={index === 1 ? "border-purple/60 p-7 shadow-glow" : "p-7"}>
            <h3 className="text-2xl font-bold">{tier}</h3>
            <p className="mt-4 text-4xl font-black">{index === 0 ? "$0" : index === 1 ? "$29" : "$99"}<span className="text-sm text-slate-400">/mo</span></p>
            <p className="mt-4 text-sm leading-6 text-slate-400">
              {index === 0 ? "Test the pipeline locally." : index === 1 ? "Scale shorts for one creator brand." : "Run clipping for teams and agencies."}
            </p>
            <Button className="mt-7 w-full" variant={index === 1 ? "primary" : "secondary"} onClick={onEnter}>Start creating</Button>
          </Card>
        ))}
      </section>
    </div>
  );
}
