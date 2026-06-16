import { Scissors, Sliders } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function ClipLabPage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Manual Clip Adjustment</p>
          <h1 className="text-3xl font-black">Clip Lab</h1>
        </div>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center flex flex-col items-center justify-center min-h-[500px]">
        <Scissors className="h-12 w-12 text-purple mb-4" />
        <h2 className="text-2xl font-bold mb-2">Interactive Timeline Editor</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          The manual clip lab allows you to override the AI's cutting decisions, reframe the face-tracking, and adjust padding. Select a processed job from the AI Studio to begin.
        </p>
        <Button disabled><Sliders className="mr-2 h-4 w-4" /> Open Timeline</Button>
      </div>
    </section>
  );
}
