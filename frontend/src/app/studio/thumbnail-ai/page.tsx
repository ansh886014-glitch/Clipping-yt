import { Image as ImageIcon, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function ThumbnailAIPage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Cover Image Generation</p>
          <h1 className="text-3xl font-black">Thumbnail AI</h1>
        </div>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center min-h-[500px] flex flex-col items-center justify-center">
        <ImageIcon className="h-12 w-12 text-purple mb-4" />
        <h2 className="text-2xl font-bold mb-2">A/B Testing Covers</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          The AI will automatically extract the most expressive frames from your video and use Stable Diffusion to enhance them into high-converting clickbait thumbnails.
        </p>
        <Button disabled><Sparkles className="mr-2 h-4 w-4" /> Generate Variations</Button>
      </div>
    </section>
  );
}
