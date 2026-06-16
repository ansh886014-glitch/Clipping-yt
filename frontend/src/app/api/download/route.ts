import { NextRequest } from "next/server";
import ytdl from "@distube/ytdl-core";

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams;
  const url = searchParams.get("url");

  if (!url || !ytdl.validateURL(url)) {
    return new Response(JSON.stringify({ error: "Invalid or missing YouTube URL" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  try {
    // Get the video info
    const info = await ytdl.getInfo(url);
    
    // Select the best stream with both audio and video (usually max 720p)
    // This is required because higher qualities are DASH streams (separate audio/video)
    const format = ytdl.chooseFormat(info.formats, { quality: "highest", filter: "audioandvideo" });

    if (!format) {
      return new Response(JSON.stringify({ error: "No suitable video format found" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      });
    }

    // Proxy the stream
    const videoStream = ytdl(url, { format });

    // Create a Web ReadableStream from the Node.js Readable stream
    const readableStream = new ReadableStream({
      start(controller) {
        videoStream.on("data", (chunk) => {
          controller.enqueue(chunk);
        });
        videoStream.on("end", () => {
          controller.close();
        });
        videoStream.on("error", (err) => {
          controller.error(err);
        });
      },
      cancel() {
        videoStream.destroy();
      }
    });

    return new Response(readableStream, {
      headers: {
        "Content-Type": "video/mp4",
        "Content-Disposition": `attachment; filename="source.mp4"`,
        // IMPORTANT: Need CORS headers if this route is hit from other origins
        "Access-Control-Allow-Origin": "*",
        "Cross-Origin-Resource-Policy": "cross-origin",
      },
    });
  } catch (error: any) {
    console.error("YouTube Download Error:", error);
    return new Response(JSON.stringify({ error: error.message || "Failed to download video" }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }
}
