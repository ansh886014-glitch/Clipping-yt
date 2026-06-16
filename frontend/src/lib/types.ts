export type ClipMoment = {
  start_time: number;
  end_time: number;
  virality_score: number;
  reason: string;
  title: string;
  hook: string;
};

export type ClipResult = {
  clip_path?: string;
  clip_url?: string;
  thumbnail_path?: string;
  thumbnail_url?: string;
  duration?: number;
  file_size_mb?: number;
  title?: string;
  upload_status?: string;
  youtube_url?: string;
  error?: string;
  language?: string;
  detected_language?: string;
  moment_data: ClipMoment;
};

export type AgentDecision = {
  agent: string;
  status: string;
  summary: string;
  confidence: number;
  payload?: Record<string, unknown>;
  created_at: string;
};

export type Job = {
  id: number;
  url: string;
  status: string;
  message?: string;
  language?: string;
  created_at: string;
  updated_at: string;
  result?: {
    original_video?: {
      title: string;
      channel: string;
      duration: number;
      thumbnail?: string;
      webpage_url?: string;
    };
    clips?: ClipResult[];
    agents?: AgentDecision[];
  };
};
