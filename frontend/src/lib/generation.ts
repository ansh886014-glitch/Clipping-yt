"use client";

export async function generateImageWithPuter(prompt: string) {
  if (typeof window === "undefined" || !window.puter?.ai?.txt2img) {
    throw new Error("Puter image generation is not available in this browser session.");
  }
  return window.puter.ai.txt2img(prompt, { model: "open-source" });
}

export async function generateVideoWithPuter(prompt: string) {
  if (typeof window === "undefined" || !window.puter?.ai?.txt2vid) {
    throw new Error("Puter video generation is not available in this browser session.");
  }
  return window.puter.ai.txt2vid(prompt, { model: "open-source" });
}
