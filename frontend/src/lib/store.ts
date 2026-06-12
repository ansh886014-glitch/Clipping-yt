"use client";

import type { Job } from "@/lib/types";
import { create } from "zustand";

type StudioState = {
  jobs: Job[];
  activeJob?: Job;
  logs: string[];
  setJobs: (jobs: Job[]) => void;
  setActiveJob: (job?: Job) => void;
  pushLog: (line: string) => void;
};

export const useStudioStore = create<StudioState>((set) => ({
  jobs: [],
  logs: [
    "Booting AI creator operating system...",
    "Viral Agent online.",
    "Editing Agent ready.",
    "Publishing Agent standing by."
  ],
  setJobs: (jobs) => set({ jobs }),
  setActiveJob: (activeJob) => set({ activeJob }),
  pushLog: (line) =>
    set((state) => ({
      logs: [...state.logs.slice(-8), line]
    }))
}));
