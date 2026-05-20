import { logger } from "../lib/logger.js";

const DID_API_KEY = process.env["DID_API_KEY"] ?? "";
const DID_BASE = "https://api.d-id.com";

export type VideoQuality = "standard" | "hd";

interface DIDTalkOptions {
  text: string;
  imageUrl: string;
  voiceId?: string;
  quality?: VideoQuality;
  expression?: string;
  movementType?: "speaking" | "idle" | "expressive";
}

export async function generateDIDVideo(
  text: string,
  imageUrl: string,
  voiceId: string = "pt-BR-ThalitaMultilingualNeural",
  quality: VideoQuality = "standard",
  expression: string = "warm",
): Promise<Buffer | null> {
  return createTalk({ text, imageUrl, voiceId, quality, expression });
}

export async function generateAnimatedAvatar(
  imageUrl: string,
  text: string,
  voiceId: string = "pt-BR-ThalitaMultilingualNeural",
): Promise<Buffer | null> {
  return createTalk({
    text,
    imageUrl,
    voiceId,
    quality: "standard",
    expression: "happy",
    movementType: "expressive",
  });
}

async function createTalk(opts: DIDTalkOptions): Promise<Buffer | null> {
  if (!DID_API_KEY) {
    logger.warn("DID_API_KEY not set — skipping D-ID video");
    return null;
  }

  const isHD = opts.quality === "hd";

  try {
    const body: Record<string, unknown> = {
      source_url: opts.imageUrl,
      script: {
        type: "text",
        input: opts.text.slice(0, 800),
        provider: {
          type: "microsoft",
          voice_id: opts.voiceId ?? "pt-BR-ThalitaMultilingualNeural",
          voice_config: {
            style: "whispering",
            rate: isHD ? "0.88" : "0.92",
            pitch: "-5%",
          },
        },
      },
      config: {
        fluent: true,
        stitch: true,
        pad_audio: isHD ? 0.5 : 0.2,
        result_format: "mp4",
        driver_url: "bank://lively",
        ...(isHD ? { sharpen: true } : {}),
      },
    };

    const createRes = await fetch(`${DID_BASE}/talks`, {
      method: "POST",
      headers: {
        Authorization: `Basic ${DID_API_KEY}`,
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(body),
    });

    if (!createRes.ok) {
      const err = await createRes.text();
      logger.error({ status: createRes.status, err }, "D-ID create failed");
      return null;
    }

    const createData = (await createRes.json()) as { id?: string };
    const talkId = createData.id;
    if (!talkId) {
      logger.error("D-ID: no talk ID returned");
      return null;
    }

    logger.info({ talkId, quality: opts.quality }, "D-ID talk created, polling...");
    // Intervalo de polling reduzido para 2 segundos para carregar mais rápido
    return pollResult(`${DID_BASE}/talks/${talkId}`, 2000);
  } catch (err) {
    logger.error({ err }, "D-ID exception");
    return null;
  }
}

async function pollResult(url: string, interval: number = 2000): Promise<Buffer | null> {
  for (let i = 0; i < 120; i++) { // Aumentado o número de tentativas
    await sleep(interval);
    const statusRes = await fetch(url, {
      headers: {
        Authorization: `Basic ${DID_API_KEY}`,
        Accept: "application/json",
      },
    });
    if (!statusRes.ok) continue;

    const data = (await statusRes.json()) as {
      status?: string;
      result_url?: string;
      error?: unknown;
    };

    if (data.status === "done" && data.result_url) {
      const videoRes = await fetch(data.result_url);
      if (!videoRes.ok) return null;
      const buf = await videoRes.arrayBuffer();
      logger.info({ kb: Math.round(buf.byteLength / 1024) }, "D-ID video ready");
      return Buffer.from(buf);
    }
    if (data.status === "error") {
      logger.error({ data }, "D-ID processing error");
      return null;
    }
  }

  logger.error("D-ID timeout");
  return null;
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}
