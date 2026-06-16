import { CloudUpload, Youtube, Instagram, Twitter } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function PublishingPage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Omnichannel Distribution</p>
          <h1 className="text-3xl font-black">Publishing</h1>
        </div>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center min-h-[500px] flex flex-col items-center justify-center">
        <CloudUpload className="h-12 w-12 text-cyan mb-4" />
        <h2 className="text-2xl font-bold mb-2">Connect Your Socials</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          Authorize the AI to automatically post your rendered clips directly to YouTube Shorts, Instagram Reels, and TikTok.
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <Button variant="secondary"><Youtube className="mr-2 h-4 w-4 text-red-500" /> Connect YouTube</Button>
          <Button variant="secondary"><Instagram className="mr-2 h-4 w-4 text-pink-500" /> Connect Instagram</Button>
          <Button variant="secondary"><Twitter className="mr-2 h-4 w-4 text-blue-400" /> Connect X</Button>
        </div>
      </div>
    </section>
  );
}
