import { pipeline, env } from "@xenova/transformers";

// Configure transformers to not download local model files but fetch them from HF Hub
env.allowLocalModels = false;

// We use the tiny english model for speed and low RAM usage in browser
const MODEL_NAME = "Xenova/whisper-tiny.en";

let transcriber: any = null;

export async function getTranscriber(onProgress?: (info: any) => void) {
  if (transcriber) return transcriber;

  // Initialize the pipeline
  transcriber = await pipeline("automatic-speech-recognition", MODEL_NAME, {
    progress_callback: onProgress,
  });

  return transcriber;
}

export async function transcribeAudio(
  audioUrl: string, 
  onProgress?: (info: any) => void
): Promise<{ text: string, chunks: { timestamp: [number, number], text: string }[] }> {
  const transcriberPipeline = await getTranscriber(onProgress);

  // Run the transcriber. Transformers.js automatically fetches and decodes the audio from URL or Blob
  const result = await transcriberPipeline(audioUrl, {
    chunk_length_s: 30,
    stride_length_s: 5,
    return_timestamps: true,
  });

  return result;
}
