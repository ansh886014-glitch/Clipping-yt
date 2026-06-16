import { Zap, ArrowRight, Activity, TrendingUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export default function ViralEnginePage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Advanced AI Detection</p>
          <h1 className="text-3xl font-black">Viral Engine</h1>
        </div>
        <Badge className="bg-cyan/10 text-cyan">Beta Access</Badge>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center">
        <Zap className="mx-auto h-12 w-12 text-cyan mb-4" />
        <h2 className="text-2xl font-bold mb-2">Configure Viral Scoring</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          Adjust the weights that the Gemma AI uses to rank clips. Focus on hooks, pacing, emotion, or controversy.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-2xl mx-auto mb-8 text-left">
           <div className="glass p-4 rounded-xl">
             <div className="flex items-center gap-2 mb-2"><Activity className="h-4 w-4 text-purple" /> <span>Pacing Bias</span></div>
             <p className="text-xs text-slate-400">Prefer fast-cuts and rapid speaking (Default: High)</p>
           </div>
           <div className="glass p-4 rounded-xl">
             <div className="flex items-center gap-2 mb-2"><TrendingUp className="h-4 w-4 text-cyan" /> <span>Trend Matching</span></div>
             <p className="text-xs text-slate-400">Cross-reference against current TikTok trends</p>
           </div>
        </div>
        <Button variant="secondary" disabled>Advanced Settings <ArrowRight className="ml-2 h-4 w-4" /></Button>
      </div>
    </section>
  );
}
