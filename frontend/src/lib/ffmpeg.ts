import { FFmpeg } from "@ffmpeg/ffmpeg";
import { fetchFile, toBlobURL } from "@ffmpeg/util";

let ffmpeg: FFmpeg | null = null;

export async function getFFmpeg(onProgress?: (progress: number) => void): Promise<FFmpeg> {
  if (ffmpeg) {
    return ffmpeg;
  }

  ffmpeg = new FFmpeg();

  if (onProgress) {
    ffmpeg.on("progress", ({ progress }) => {
      onProgress(progress);
    });
  }

  const baseURL = "https://unpkg.com/@ffmpeg/core@0.12.6/dist/esm";
  const coreURL = await toBlobURL(`${baseURL}/ffmpeg-core.js`, "text/javascript");
  const wasmURL = await toBlobURL(`${baseURL}/ffmpeg-core.wasm`, "application/wasm");

  await ffmpeg.load({
    coreURL,
    wasmURL,
  });

  return ffmpeg;
}

export async function trimVideo(
  ffmpegInstance: FFmpeg,
  inputFileData: Uint8Array,
  startTime: number,
  duration: number,
  outputFileName: string = "output.mp4"
): Promise<Uint8Array> {
  // Write the input file to the virtual filesystem
  const inputFileName = "input.mp4";
  await ffmpegInstance.writeFile(inputFileName, inputFileData);

  // Run the FFmpeg command
  // -ss = start time
  // -t = duration
  // -c copy = fast stream copy without re-encoding
  await ffmpegInstance.exec([
    "-i", inputFileName,
    "-ss", startTime.toString(),
    "-t", duration.toString(),
    "-c", "copy",
    outputFileName
  ]);

  // Read the output file
  const data = await ffmpegInstance.readFile(outputFileName);
  
  // Clean up
  await ffmpegInstance.deleteFile(inputFileName);
  await ffmpegInstance.deleteFile(outputFileName);

  return data as Uint8Array;
}
