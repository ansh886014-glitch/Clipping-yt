import { Loader2 } from "lucide-react";

export default function StudioLoading() {
  return (
    <div className="grid h-[calc(100vh-2rem)] min-w-0 place-items-center rounded-2xl border border-white/5 bg-white/[0.02]">
      <div className="flex flex-col items-center gap-4 text-slate-400">
        <Loader2 className="h-8 w-8 animate-spin text-cyan" />
        <p className="animate-pulse text-sm font-medium">Loading Tool...</p>
      </div>
    </div>
  );
}
