import { Server, Database, Key } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function SystemPage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Environment Configuration</p>
          <h1 className="text-3xl font-black">System</h1>
        </div>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center min-h-[500px] flex flex-col items-center justify-center">
        <Server className="h-12 w-12 text-slate-400 mb-4" />
        <h2 className="text-2xl font-bold mb-2">Backend & Storage</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          Manage your API keys, backend connection URLs, and Supabase integration.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-2xl mx-auto w-full text-left">
           <div className="glass p-4 rounded-xl">
             <div className="flex items-center gap-2 mb-2 font-bold"><Database className="h-4 w-4" /> Local SQLite</div>
             <p className="text-xs text-slate-400">Jobs and clips are currently stored locally on the backend filesystem.</p>
           </div>
           <div className="glass p-4 rounded-xl">
             <div className="flex items-center gap-2 mb-2 font-bold"><Key className="h-4 w-4" /> API Keys</div>
             <p className="text-xs text-slate-400">OpenRouter (Gemma) configured via environment variables.</p>
           </div>
        </div>
      </div>
    </section>
  );
}
