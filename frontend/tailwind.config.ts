import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/app/**/*.{ts,tsx}",
    "./src/components/**/*.{ts,tsx}",
    "./src/lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        background: "#050816",
        card: "rgba(255,255,255,0.04)",
        cyan: "#00E5FF",
        purple: "#7C3AED",
        ink: "#EAF2FF"
      },
      fontFamily: {
        sans: ["Inter", "Satoshi", "SF Pro Display", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["Satoshi", "Inter", "SF Pro Display", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["SFMono-Regular", "Consolas", "ui-monospace", "monospace"]
      },
      boxShadow: {
        glow: "0 0 48px rgba(124, 58, 237, 0.36)",
        cyan: "0 0 38px rgba(0, 229, 255, 0.28)"
      }
    }
  },
  plugins: []
};

export default config;
