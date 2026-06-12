import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cn } from "@/lib/utils";

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  asChild?: boolean;
  variant?: "primary" | "secondary" | "ghost";
};

export function Button({ className, asChild, variant = "primary", ...props }: ButtonProps) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      className={cn(
        "inline-flex h-11 items-center justify-center gap-2 rounded-xl px-5 text-sm font-semibold transition duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan/70 disabled:pointer-events-none disabled:opacity-50",
        variant === "primary" &&
          "bg-gradient-to-r from-purple to-fuchsia-500 text-white shadow-glow hover:scale-[1.02]",
        variant === "secondary" &&
          "border border-white/10 bg-white/[0.06] text-white hover:border-cyan/40 hover:bg-cyan/10",
        variant === "ghost" && "text-slate-300 hover:bg-white/[0.06] hover:text-white",
        className
      )}
      {...props}
    />
  );
}
