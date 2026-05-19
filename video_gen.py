"""
DoramaAI — Gerador de Videos Cinematograficos
Ken Burns effect (zoom+pan) via ffmpeg + voz gTTS
Versao melhorada: voz suave, movimento mais dinamico, todas as imagens
"""

import os
import io
import asyncio
import tempfile
import textwrap
from typing import Optional

import httpx
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 25
IMG_DUR = 12     # segundos por imagem (mais tempo para historias longas)
FADE = 2.0       # fade in/out mais suave
TITLE_DUR = 5    # segundos do frame de titulo

# Imagens sedutoras por drama (cenas de cada dorama)
DRAMA_SCENES = {
    1: [  # Desejo Proibido
        "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=1280&q=90",
        "https://images.unsplash.com/photo-1516589178581-6cd7833ae3b2?w=1280&q=90",
        "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=1280&q=90",
        "https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=1280&q=90",
    ],
    2: [  # Noite de Segredos
        "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?w=1280&q=90",
        "https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?w=1280&q=90",
        "https://images.unsplash.com/photo-1469334031218-e382a71b716b?w=1280&q=90",
        "https://images.unsplash.com/photo-1500917293891-ef795e70e1f6?w=1280&q=90",
    ],
    3: [  # Dragao e Fenix
        "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=1280&q=90",
        "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=1280&q=90",
        "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=1280&q=90",
        "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=1280&q=90",
    ],
    4: [  # Amnesia do Coracao
        "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=1280&q=90",
        "https://images.unsplash.com/photo-1516726817505-f5ed825624d8?w=1280&q=90",
        "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=1280&q=90",
        "https://images.unsplash.com/photo-1521119989659-a83eee488004?w=1280&q=90",
    ],
    5: [  # Executiva de Seda
        "https://images.unsplash.com/photo-1488716820095-cbe80883c496?w=1280&q=90",
        "https://images.unsplash.com/photo-1542740348-39501cd6e2b4?w=1280&q=90",
        "https://images.unsplash.com/photo-1519699047748-de8e457a634e?w=1280&q=90",
        "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=1280&q=90",
    ],
}

# Padroes de movimento Ken Burns variados para cada imagem
KEN_BURNS_PATTERNS = [
    # Padrao 0: Zoom in suave + pan para direita
    {
        "zoom": "min(1+0.0008*on,1.3)",
        "x": "iw/2-(iw/zoom/2)+on*0.4",
        "y": "ih/2-(ih/zoom/2)",
    },
    # Padrao 1: Zoom in + pan para esquerda e baixo
    {
        "zoom": "min(1+0.0006*on,1.2)",
        "x": "iw/2-(iw/zoom/2)-on*0.3",
        "y": "ih/2-(ih/zoom/2)+on*0.15",
    },
    # Padrao 2: Zoom out lento + pan diagonal
    {
        "zoom": "max(1.3-0.0005*on,1.0)",
        "x": "iw/2-(iw/zoom/2)+on*0.2",
        "y": "ih/2-(ih/zoom/2)-on*0.1",
    },
    # Padrao 3: Zoom in forte + pan para cima
    {
        "zoom": "min(1+0.001*on,1.35)",
        "x": "iw/2-(iw/zoom/2)",
        "y": "ih/2-(ih/zoom/2)-on*0.25",
    },
    # Padrao 4: Zoom suave + pan circular (direita+baixo)
    {
        "zoom": "min(1+0.0007*on,1.25)",
        "x": "iw/2-(iw/zoom/2)+on*0.35",
        "y": "ih/2-(ih/zoom/2)+on*0.2",
    },
]


# -- Helpers --

async def _baixar(url: str) -> Optional[bytes]:
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
            r = await c.get(url)
            r.raise_for_status()
            return r.content
    except Exception as e:
        print(f"[video_gen] download error {url}: {e}")
        return None


def _processar_imagem(data: bytes) -> Optional[str]:
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
        ratio_img = img.width / img.height
        ratio_tgt = W / H
        if ratio_img > ratio_tgt:
            nw = int(img.height * ratio_tgt)
            off = (img.width - nw) // 2
            img = img.crop((off, 0, off + nw, img.height))
        else:
            nh = int(img.width / ratio_tgt)
            off = (img.height - nh) // 2
            img = img.crop((0, off, img.width, off + nh))
        img = img.resize((W, H), Image.LANCZOS)
        tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
        img.save(tmp.name, "JPEG", quality=92)
        tmp.close()
        return tmp.name
    except Exception as e:
        print(f"[video_gen] image error: {e}")
        return None


def _titulo_frame(titulo: str, subtitulo: str) -> Optional[str]:
    try:
        img = Image.new("RGB", (W, H), (5, 0, 10))
        draw = ImageDraw.Draw(img)
        for y in range(H):
            r = int(15 + 25 * y / H)
            g = 0
            b = int(10 + 20 * y / H)
            draw.line([(0, y), (W, y)], fill=(r, g, b))

        try:
            f_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 56)
            f_mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
            f_sm  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        except Exception:
            f_big = ImageFont.load_default()
            f_mid = f_big
            f_sm  = f_big

        def centered(text, font, y, color):
            bb = draw.textbbox((0, 0), text, font=font)
            x = (W - (bb[2] - bb[0])) // 2
            draw.text((x, y), text, fill=color, font=font)

        centered("D O R A M A A I", f_sm, 55, (200, 60, 90))
        draw.line([(W // 4, 105), (3 * W // 4, 105)], fill=(200, 60, 90), width=2)

        lines = textwrap.wrap(titulo, width=32)
        y0 = H // 2 - len(lines) * 36
        for line in lines:
            centered(line, f_big, y0, (255, 235, 235))
            y0 += 72

        if subtitulo:
            for line in textwrap.wrap(subtitulo, width=55)[:2]:
                centered(line, f_mid, y0 + 12, (180, 160, 160))
                y0 += 38

        draw.line([(W // 4, H - 90), (3 * W // 4, H - 90)], fill=(200, 60, 90), width=2)
        centered("Gerado por Inteligencia Artificial", f_sm, H - 72, (100, 90, 90))

        tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
        img.save(tmp.name, "JPEG", quality=95)
        tmp.close()
        return tmp.name
    except Exception as e:
        print(f"[video_gen] title frame error: {e}")
        return None


def _gerar_audio_sync(texto: str, lang: str, tld: str) -> Optional[str]:
    """Gera audio com voz LENTA e suave (slow=True para tom mais sensual)."""
    try:
        tts = gTTS(text=texto, lang=lang, tld=tld, slow=True)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tts.save(tmp.name)
        tmp.close()
        return tmp.name
    except Exception as e:
        print(f"[video_gen] TTS error: {e}")
        return None


# -- Gerador principal --

async def gerar_video(
    drama_id: int,
    titulo_drama: str,
    ep_numero: int,
    titulo_ep: str,
    sinopse: str,
    voz: tuple,
) -> Optional[bytes]:
    """
    Gera video MP4 cinematografico com voz integrada nas imagens.
    Audio + imagens em movimento tudo no mesmo arquivo.
    Retorna bytes do MP4 ou None em caso de erro.
    """
    tmp_files: list[str] = []
    loop = asyncio.get_event_loop()

    try:
        lang, tld = voz

        # 1. Audio TTS — narracao longa e suave
        texto_narrado = (
            f"{titulo_drama}... "
            f"Episodio {ep_numero}... {titulo_ep}... "
            f"{sinopse}"
        )
        audio_path = await loop.run_in_executor(
            None, _gerar_audio_sync, texto_narrado, lang, tld
        )
        if not audio_path:
            return None
        tmp_files.append(audio_path)

        # 2. Frame de titulo
        titulo_path = await loop.run_in_executor(
            None, _titulo_frame,
            f"Ep {ep_numero}: {titulo_ep}", titulo_drama
        )
        if titulo_path:
            tmp_files.append(titulo_path)

        # 3. Imagens do dorama — usar TODAS as imagens disponiveis
        urls = DRAMA_SCENES.get(drama_id, list(DRAMA_SCENES.values())[0])
        img_paths: list[str] = []
        for url in urls:
            data = await _baixar(url)
            if data:
                p = await loop.run_in_executor(None, _processar_imagem, data)
                if p:
                    img_paths.append(p)
                    tmp_files.append(p)

        if not img_paths:
            return None

        # 4. Montar inputs e filter_complex para ffmpeg
        ffmpeg_inputs: list[str] = []
        clips: list[tuple[str, int]] = []

        if titulo_path:
            ffmpeg_inputs += ["-loop", "1", "-t", str(TITLE_DUR), "-i", titulo_path]
            clips.append(("titulo", TITLE_DUR))

        for p in img_paths:
            ffmpeg_inputs += ["-loop", "1", "-t", str(IMG_DUR), "-i", p]
            clips.append(("img", IMG_DUR))

        n = len(clips)
        filter_parts: list[str] = []
        img_index = 0

        for i, (tipo, dur) in enumerate(clips):
            fo_start = max(0, dur - FADE)
            if tipo == "titulo":
                f = (
                    f"[{i}:v]"
                    f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                    f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
                    f"setsar=1,"
                    f"fade=t=in:st=0:d={FADE},"
                    f"fade=t=out:st={fo_start}:d={FADE}[v{i}]"
                )
            else:
                # Selecionar padrao Ken Burns variado para cada imagem
                pattern = KEN_BURNS_PATTERNS[img_index % len(KEN_BURNS_PATTERNS)]
                img_index += 1
                f = (
                    f"[{i}:v]"
                    f"scale=8000:-1,"
                    f"zoompan=z='{pattern['zoom']}':"
                    f"x='{pattern['x']}':y='{pattern['y']}':"
                    f"d={dur * FPS}:s={W}x{H}:fps={FPS},"
                    f"setsar=1,"
                    f"fade=t=in:st=0:d={FADE},"
                    f"fade=t=out:st={fo_start}:d={FADE}[v{i}]"
                )
            filter_parts.append(f)

        concat_in = "".join(f"[v{i}]" for i in range(n))
        filter_parts.append(f"{concat_in}concat=n={n}:v=1:a=0[vout]")
        filter_complex = ";".join(filter_parts)

        # 5. Output temp file
        out_tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        out_path = out_tmp.name
        out_tmp.close()
        tmp_files.append(out_path)

        # 6. Executar ffmpeg — video + audio integrados
        cmd = (
            ffmpeg_inputs
            + ["-i", audio_path]
            + ["-filter_complex", filter_complex]
            + ["-map", "[vout]", "-map", f"{n}:a:0"]
            + ["-shortest"]
            + ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "28"]
            + ["-c:a", "aac", "-b:a", "128k"]
            + ["-movflags", "+faststart"]
            + ["-y", out_path]
        )

        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
        except asyncio.TimeoutError:
            proc.kill()
            print("[video_gen] ffmpeg timeout")
            return None

        if proc.returncode != 0:
            print(f"[video_gen] ffmpeg failed: {stderr.decode()[-500:]}")
            return None

        with open(out_path, "rb") as f:
            data = f.read()
        print(f"[video_gen] video ok: {len(data)//1024}KB")
        return data

    except Exception as e:
        print(f"[video_gen] error: {e}")
        return None
    finally:
        for p in tmp_files:
            try:
                os.unlink(p)
            except Exception:
                pass
