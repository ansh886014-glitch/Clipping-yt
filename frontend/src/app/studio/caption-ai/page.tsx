import { Captions, Type } from "lucide-react";

export default function CaptionAIPage() {
  return (
    <section className="grid min-w-0 gap-4">
      <header className="glass flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-sm text-slate-400">Subtitle Generation</p>
          <h1 className="text-3xl font-black">Caption AI</h1>
        </div>
      </header>
      
      <div className="rounded-2xl border border-white/5 bg-white/[0.02] p-8 text-center min-h-[500px] flex flex-col items-center justify-center">
        <Captions className="h-12 w-12 text-cyan mb-4" />
        <h2 className="text-2xl font-bold mb-2">Style Your Subtitles</h2>
        <p className="text-slate-400 max-w-lg mx-auto mb-6">
          Choose from popular preset subtitle styles like "Hormozi", "Ali Abdaal", or customize your own fonts, colors, and word-level animations.
        </p>
        <div className="glass p-6 rounded-xl flex items-center gap-4">
           <Type className="h-8 w-8" />
           <div className="text-left">
             <h3 className="font-bold">Current Font: Montserrat Black</h3>
             <p className="text-sm text-slate-400">Highlight Color: #00FFCC</p>
           </div>
        </div>
      </div>
    </section>
  );
}
