"use client";

import { usePathname } from "next/navigation";
import Link from "next/link";
import {
  Captions,
  CloudUpload,
  Image as ImageIcon,
  Scissors,
  Server,
  Sparkles,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { Button } from "@/components/ui/button";

const studioNav: [string, LucideIcon, string][] = [
  ["AI Studio", Sparkles, "/studio"],
  ["Viral Engine", Zap, "/studio/viral-engine"],
  ["Clip Lab", Scissors, "/studio/clip-lab"],
  ["Caption AI", Captions, "/studio/caption-ai"],
  ["Thumbnail AI", ImageIcon, "/studio/thumbnail-ai"],
  ["Publishing", CloudUpload, "/studio/publishing"],
  ["System", Server, "/studio/system"],
];

export function StudioSidebar() {
  const pathname = usePathname();

  return (
    <aside className="glass sticky top-4 hidden h-[calc(100vh-2rem)] rounded-2xl p-5 lg:block">
      <Link href="/" className="flex items-center gap-3 text-xl font-black">
        <span className="grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br from-cyan to-purple overflow-hidden">
          <img src="/logo.png" alt="Logo" className="h-full w-full object-cover" />
        </span>
        AI Shorts Clipper
      </Link>
      <Link href="/studio" passHref legacyBehavior>
        <Button className="mt-6 w-full">Create New</Button>
      </Link>
      <nav className="mt-8 grid gap-2 text-sm">
        {studioNav.map(([label, Icon, href]) => {
          const isActive = pathname === href;
          return (
            <Link
              key={label}
              href={href as any}
              className={`flex h-11 items-center gap-3 rounded-xl px-3 transition-colors ${
                isActive
                  ? "bg-cyan/20 text-cyan font-bold"
                  : "text-slate-300 hover:bg-white/[0.06] hover:text-white"
              }`}
            >
              <Icon className="h-4 w-4" /> {label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
