import { NextResponse } from "next/server";

export async function GET() {
  const backendUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
  return NextResponse.json({
    ok: true,
    nvidiaConfigured: Boolean(process.env.NVIDIA_API_KEY),
    supabaseConfigured: Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY),
    backendConfigured: Boolean(backendUrl),
    backendUrl
  });
}
