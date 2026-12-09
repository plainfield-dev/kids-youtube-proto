#!/usr/bin/env python3
"""High-quality 2D kids animation compositor & fast ffmpeg pipe renderer."""
import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_DIR = "/home/antigravity/plainfield-dev/kids-youtube-proto"
CHARS_DIR = os.path.join(REPO_DIR, "assets", "chars")
BGS_DIR = os.path.join(REPO_DIR, "assets", "bgs")

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class AssetBank:
    """Loads and caches backgrounds & transparent characters/props for fast rendering."""
    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self._bgs = {}
        self._chars = {}
        self._fonts = {}

    def font(self, size: int) -> ImageFont.FreeTypeFont:
        if size not in self._fonts:
            self._fonts[size] = load_font(size)
        return self._fonts[size]

    def bg(self, name: str, scale: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0) -> Image.Image:
        """Return RGB background frame of exact (w, h) with optional smooth zoom/pan."""
        if name not in self._bgs:
            path = os.path.join(BGS_DIR, f"{name}.jpg")
            im = Image.open(path).convert("RGB")
            # Pre-scale base to 1.25x target so zooming up to 1.25x is crisp & fast
            bw = int(self.w * 1.25)
            bh = int(self.h * 1.25)
            self._bgs[name] = im.resize((bw, bh), Image.Resampling.LANCZOS)

        base = self._bgs[name]
        bw, bh = base.size
        s = max(1.0, min(1.24, scale))
        crop_w = int(bw / s)
        crop_h = int(bh / s)
        cx = bw / 2.0 + pan_x * (bw - crop_w) * 0.5
        cy = bh / 2.0 + pan_y * (bh - crop_h) * 0.5
        x0 = int(max(0, min(bw - crop_w, cx - crop_w / 2.0)))
        y0 = int(max(0, min(bh - crop_h, cy - crop_h / 2.0)))
        cropped = base.crop((x0, y0, x0 + crop_w, y0 + crop_h))
        return cropped.resize((self.w, self.h), Image.Resampling.BILINEAR)

    def char(self, name: str) -> Image.Image:
        if name not in self._chars:
            path = os.path.join(CHARS_DIR, f"{name}.png")
            self._chars[name] = Image.open(path).convert("RGBA")
        return self._chars[name]


def paste_sprite(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    cy: float,
    height_px: float,
    squash_x: float = 1.0,
    squash_y: float = 1.0,
    angle_deg: float = 0.0,
    flip_x: bool = False,
    anchor: str = "bottom",
    draw_shadow: bool = True,
):
    """Draw a transparent character/prop with squash-stretch, rotation, horizontal flip, and soft ground shadow."""
    sw, sh = sprite.size
    aspect = sw / max(1, sh)
    th = max(8, int(round(height_px * squash_y)))
    tw = max(8, int(round(height_px * aspect * abs(squash_x))))

    im = sprite.resize((tw, th), Image.Resampling.BILINEAR)
    if flip_x or squash_x < 0:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if abs(angle_deg) > 0.5:
        im = im.rotate(angle_deg, resample=Image.Resampling.BILINEAR, expand=True)

    iw, ih = im.size
    px = int(round(cx - iw / 2.0))
    if anchor == "bottom":
        py = int(round(cy - ih))
    else:
        py = int(round(cy - ih / 2.0))

    if draw_shadow and anchor == "bottom":
        # Subtle warm contact shadow on ground
        sh_w = max(20, int(tw * 0.62))
        sh_h = max(10, int(sh_w * 0.18))
        overlay = Image.new("RGBA", (sh_w, sh_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        d.ellipse([0, 0, sh_w - 1, sh_h - 1], fill=(45, 35, 25, 60))
        canvas.paste(overlay, (int(cx - sh_w / 2), int(cy - sh_h * 0.45)), overlay)

    canvas.paste(im, (px, py), im)


def draw_pop_badge(
    canvas: Image.Image,
    text: str,
    cx: float,
    cy: float,
    font: ImageFont.FreeTypeFont,
    bg_color: tuple,
    text_color: tuple = (255, 255, 255),
    border_color: tuple = (255, 255, 255),
    scale: float = 1.0,
):
    """Draw a vibrant kids-TV pill badge with bold outlined text."""
    if scale <= 0.05 or not text:
        return
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x = int(42 * scale)
    pad_y = int(22 * scale)
    bw = int(tw + pad_x * 2)
    bh = int(th + pad_y * 2)
    x0 = int(cx - bw / 2)
    y0 = int(cy - bh / 2)
    x1 = x0 + bw
    y1 = y0 + bh
    radius = bh // 2

    # Drop shadow
    draw.rounded_rectangle([x0 + 5, y0 + 8, x1 + 5, y1 + 8], radius=radius, fill=(30, 30, 50))
    # Main pill
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=bg_color, outline=border_color, width=max(4, int(7 * scale)))

    # Centered text with crisp dark outline
    tx = cx - tw / 2 - bbox[0]
    ty = cy - th / 2 - bbox[1]
    draw.text((tx, ty), text, font=font, fill=text_color, stroke_width=4, stroke_fill=(45, 30, 20))


def draw_confetti_and_sparkles(canvas: Image.Image, t: float, seed: int = 1, count: int = 24, palette=None):
    """Draw lively floating confetti dots and 4-point sparkles."""
    if palette is None:
        palette = [
            (255, 75, 92),
            (56, 182, 255),
            (255, 212, 59),
            (72, 213, 108),
            (255, 133, 192),
            (175, 115, 255),
        ]
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    rng = np.random.default_rng(seed)
    xs = rng.uniform(0.05, 0.95, count) * w
    ys0 = rng.uniform(0.0, 1.0, count) * h
    speeds = rng.uniform(90.0, 220.0, count)
    sizes = rng.uniform(10.0, 22.0, count)
    phases = rng.uniform(0.0, 2 * math.pi, count)

    for i in range(count):
        col = palette[i % len(palette)]
        x = xs[i] + math.sin(t * 2.5 + phases[i]) * 35.0
        y = (ys0[i] + t * speeds[i]) % (h + 60) - 30
        sz = sizes[i] * (0.75 + 0.35 * math.sin(t * 6.0 + phases[i]))
        if i % 3 == 0:
            # 4-point star sparkle
            pts = [
                (x, y - sz), (x + sz * 0.32, y - sz * 0.32),
                (x + sz, y), (x + sz * 0.32, y + sz * 0.32),
                (x, y + sz), (x - sz * 0.32, y + sz * 0.32),
                (x - sz, y), (x - sz * 0.32, y - sz * 0.32),
            ]
            draw.polygon(pts, fill=(255, 252, 210), outline=col)
        else:
            draw.ellipse([x - sz * 0.55, y - sz * 0.55, x + sz * 0.55, y + sz * 0.55], fill=col, outline=(255, 255, 255), width=2)


def draw_stomp_burst(canvas: Image.Image, cx: float, cy: float, progress: float, color=(255, 80, 80)):
    """Expanding cartoon impact ring when character stomps."""
    if progress < 0.0 or progress > 1.0:
        return
    draw = ImageDraw.Draw(canvas)
    rx = int(50 + progress * 220)
    ry = int(18 + progress * 65)
    width = max(2, int((1.0 - progress) * 14))
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=width)
    draw.ellipse([cx - rx * 0.7, cy - ry * 0.7, cx + rx * 0.7, cy + ry * 0.7], outline=(255, 240, 140), width=max(2, width - 3))


class VideoPipeWriter:
    """Streams RGB24 PIL frames directly into ffmpeg alongside a WAV audio track."""
    def __init__(self, out_mp4: str, audio_wav: str, width: int, height: int, fps: int = 24, crf: int = 22, maxrate: str = None):
        self.width = width
        self.height = height
        cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}",
            "-r", str(fps),
            "-i", "-",
            "-i", audio_wav,
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", str(crf),
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-shortest",
            "-movflags", "+faststart",
        ]
        if maxrate:
            cmd.extend(["-maxrate", maxrate, "-bufsize", maxrate])
        cmd.append(out_mp4)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, img: Image.Image):
        if img.mode != "RGB":
            img = img.convert("RGB")
        self.proc.stdin.write(img.tobytes())

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        ret = self.proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg exited with code {ret}")
