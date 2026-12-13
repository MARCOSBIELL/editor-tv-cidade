#!/usr/bin/env python3
"""Render TV Cidade (padrao v4, 13/12/2026) parametrizavel para GitHub Actions.

Video original inteiro (contain, sem zoom/crop), tarja desce 0,5s com radar,
nome de baixo pra cima, recolhe aos 10s e fica bolinha menor com "TV Cidade"
embaixo, etiqueta + manchete (max. 2 linhas) na area segura, degrade inferior
bem suave e presente, timestamps VFR preservados, audio original copiado.
"""
import argparse, json, subprocess, sys, textwrap, time
from PIL import Image, ImageDraw, ImageFont

BLUE = (32, 70, 155)
RED = (207, 47, 35)
AUTHORS = {"daniel": "Daniel Costa", "marcos": "Marcos Gomes",
           "wallace": "Wallace Benzabat"}


def probe(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,avg_frame_rate,r_frame_rate",
         "-show_entries", "format=duration", "-of", "json", path])
    return json.loads(out)


def wrap_headline(draw, text, font_path, max_w, start_size):
    size = start_size
    while size >= 34:
        font = ImageFont.truetype(font_path, size)
        words, lines, cur = text.upper().split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textbbox((0, 0), trial, font=font)[2] <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
        if len(lines) <= 2 and all(
                draw.textbbox((0, 0), ln, font=font)[2] <= max_w for ln in lines):
            return lines, font, size
        size -= 4
    font = ImageFont.truetype(font_path, 34)
    return [text.upper()[:42], text.upper()[42:84]], font, 34


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--etiqueta", default="TERESÓPOLIS")
    ap.add_argument("--manchete", required=True)
    ap.add_argument("--autor", default="daniel", choices=list(AUTHORS))
    ap.add_argument("--width", type=int, default=1080, choices=[1080, 720])
    ap.add_argument("--logo", default="assets/logo-emblem.png")
    ap.add_argument("--bebas", default="/tmp/BebasNeue-Regular.ttf")
    ap.add_argument("--noto", default="/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf")
    a = ap.parse_args()

    W = a.width; H = int(W * 16 / 9); S = W / 1080.0
    def px(v): return int(round(v * S))

    info = probe(a.input)
    streams = info.get("streams", [])
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    dur = float(info.get("format", {}).get("duration") or 0)

    # ---- base estatica: degrade + etiqueta + manchete (video todo) ----
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad_h = px(1150)
    grad = Image.new("RGBA", (W, grad_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(grad_h):
        p = y / grad_h
        gd.line([(0, y), (W, y)], fill=(4, 10, 26, int(232 * p ** 1.3)))
    base.paste(grad, (0, H - grad_h), grad)
    d = ImageDraw.Draw(base)
    f_tag = ImageFont.truetype(a.bebas, px(52))
    tag = a.etiqueta.upper()
    tw = d.textbbox((0, 0), tag, font=f_tag)[2]
    # bloco termina 430px (escala 1080) acima do rodape: area segura Instagram
    d.rounded_rectangle([px(72), H - px(648), px(72) + tw + px(48), H - px(576)],
                        radius=px(36), fill=RED + (255,))
    d.text((px(96), H - px(640)), tag, font=f_tag, fill=(255, 255, 255, 255))
    max_w = W - px(72) - px(170)  # margem esquerda + coluna de botoes
    lines, f_head, _ = wrap_headline(d, a.manchete, a.bebas, max_w, px(94))
    line_h = int(f_head.size * 1.11)
    y0 = H - px(556) + (2 - len(lines)) * line_h
    for i, line in enumerate(lines):
        y = y0 + i * line_h
        d.text((px(74), y + px(3)), line, font=f_head, fill=(0, 0, 0, 140))
        d.text((px(72), y), line, font=f_head, fill=(255, 255, 255, 255))

    # ---- tarja + logo ----
    BAR_X, BAR_W = px(56), px(72)
    CX = BAR_X + BAR_W // 2
    fbar = ImageFont.truetype(a.noto, px(46))
    btw = ImageDraw.Draw(Image.new("RGB", (10, 10))).textbbox(
        (0, 0), "TV Cidade", font=fbar)[2]
    BAR_H = btw + px(90)
    tmp = Image.new("RGBA", (btw + px(10), px(66)), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((0, px(2)), "TV Cidade", font=fbar,
                             fill=(255, 255, 255, 255))
    bar_text = tmp.rotate(90, expand=True)  # le de baixo pra cima
    logo = Image.open(a.logo).convert("RGBA")

    def frame(t):
        img = base.copy()
        dr = ImageDraw.Draw(img, "RGBA")
        cy = px(130)
        if t >= 0.5:
            fade = 1.0 if t < 10 else max(0.0, 1 - (t - 10) / 0.6)
            for k in range(3):
                ph = (((t - 0.5) * 0.55) + k / 3) % 1.0
                r = px(50 + ph * 230)
                alpha = int(215 * (1 - ph) * fade)
                if alpha > 0:
                    dr.ellipse([CX - r, cy - r, CX + r, cy + r],
                               outline=BLUE + (alpha,), width=max(2, px(6)))
            if fade > 0:
                rr = px(11)
                dr.ellipse([CX - rr, cy - rr, CX + rr, cy + rr],
                           fill=BLUE + (int(255 * fade),))
        bh = int(BAR_H * (min(1, t / 0.5) if t < 10
                          else max(0, 1 - (t - 10) / 0.6)))
        if bh > 0:
            dr.rectangle([BAR_X, 0, BAR_X + BAR_W, bh], fill=BLUE + (255,))
        if bh >= BAR_H - px(4):
            dr.rectangle([BAR_X, BAR_H, BAR_X + BAR_W, BAR_H + px(30)],
                         fill=(255, 255, 255, 255))
            img.paste(bar_text, (CX - bar_text.width // 2,
                                 BAR_H - bar_text.height - px(20)), bar_text)
        if t > 0.45:
            p = 0.0 if t < 10 else min(1, (t - 10) / 0.6)
            pe = p * p * (3 - 2 * p)
            d_logo = int(px(154) + (px(84) - px(154)) * pe)
            cy_logo = int((BAR_H + px(48) + px(77)) * (1 - pe) + px(84) * pe)
            lg = logo.resize((d_logo, d_logo), Image.LANCZOS)
            img.paste(lg, (CX - d_logo // 2, cy_logo - d_logo // 2), lg)
            if pe > 0:
                f_nome = ImageFont.truetype(a.noto, px(34))
                nome = Image.new("RGBA", (px(320), px(56)), (0, 0, 0, 0))
                nd = ImageDraw.Draw(nome)
                nw = nd.textbbox((0, 0), "TV Cidade", font=f_nome)[2]
                nd.text(((px(320) - nw) // 2 + px(2), px(4)), "TV Cidade",
                        font=f_nome, fill=(0, 0, 0, int(115 * pe)))
                nd.text(((px(320) - nw) // 2, px(2)), "TV Cidade",
                        font=f_nome, fill=(255, 255, 255, int(255 * pe)))
                img.paste(nome, (CX - px(160), cy_logo + d_logo // 2 + px(8)), nome)
        return img

    # overlay animado 0..11s; ultimo frame repetido ate o fim
    overlay = "/tmp/overlay-tv-cidade.mov"
    fps_num, fps_den = 30000, 1001
    fps = fps_num / fps_den
    n = int(11.0 * fps) + 1
    t0 = time.time()
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
         "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", f"{fps_num}/{fps_den}",
         "-i", "-", "-c:v", "qtrle", overlay], stdin=subprocess.PIPE)
    for i in range(n):
        proc.stdin.write(frame(i / fps).tobytes())
    proc.stdin.close(); proc.wait()
    print(f"overlay {n} frames em {time.time()-t0:.1f}s", flush=True)

    t0 = time.time()
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x10294F,setsar=1[bg];"
          f"[bg][1:v]overlay=0:0:eof_action=repeat[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", a.input, "-i", overlay,
           "-filter_complex", fc, "-map", "[v]"]
    if has_audio:
        cmd += ["-map", "0:a", "-c:a", "copy"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-fps_mode", "passthrough",
            "-metadata", f"artist={AUTHORS[a.autor]}",
            "-metadata", "comment=TV Cidade - render GitHub Actions",
            "-movflags", "+faststart", a.output]
    subprocess.run(cmd, check=True)
    print(f"render em {time.time()-t0:.1f}s -> {a.output} "
          f"(entrada {dur:.1f}s, audio={'copiado' if has_audio else 'sem audio'})")


if __name__ == "__main__":
    main()
