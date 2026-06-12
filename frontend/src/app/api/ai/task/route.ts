import { NextResponse } from "next/server";

export async function POST(request: Request) {
  try {
    const { task } = await request.json();
    const apiKey = process.env.NVIDIA_API_KEY;
    const baseUrl = process.env.NVIDIA_BASE_URL ?? "https://integrate.api.nvidia.com/v1";
    const model = process.env.NVIDIA_LLM_MODEL ?? "deepseek-ai/deepseek-v4-pro";

    if (!apiKey) {
      return NextResponse.json(
        {
          error: "NVIDIA_API_KEY is not configured on the Next.js server. Add it to `.env.local` or your deployment environment to enable the task agent."
        },
        { status: 503 }
      );
    }

    const response = await fetch(`${baseUrl}/chat/completions`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        model,
        messages: [
          {
            role: "system",
            content:
              "You are an agentic coding and real-world task operator. Break work into small steps, identify blockers, and produce practical implementation instructions or code. Be concise."
          },
          { role: "user", content: task }
        ],
        temperature: 0.4,
        top_p: 0.9,
        max_tokens: 1800,
        extra_body: { chat_template_kwargs: { thinking: false } }
      })
    });

    if (!response.ok) {
      return NextResponse.json({ error: `NVIDIA request failed: ${response.status}` }, { status: response.status });
    }

    const data = await response.json();
    return NextResponse.json({ result: data.choices?.[0]?.message?.content ?? "" });
  } catch (error) {
    return NextResponse.json(
      {
        error: `Task agent request failed: ${error instanceof Error ? error.message : "Unknown error"}`
      },
      { status: 500 }
    );
  }
}
