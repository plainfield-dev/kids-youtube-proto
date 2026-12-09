#!/usr/bin/env python3
"""High-fluidity 2D kids motion-graphics & multi-layer parallax compositor (24fps full-motion).
Features:
- Smooth eased camera motion (continuous dolly-in/out, track pan, gentle breathing float)
- 5-layer depth parallax:
    Layer 0: Sky/rays rotating sunburst & soft depth glow
    Layer 1: Midground storybook stage (1.0x camera parallax)
    Layer 2: Mid-far floating orbiting props & clouds (1.25x parallax)
    Layer 3: Hero characters with squash/stretch, breathing, ground shadow (1.45x parallax)
    Layer 4: Foreground bokeh orbs & fast-drifting rotating props (2.15x parallax!)
    Layer 5: Elastic pop-in badges + smooth iris/wipe/zoom-punch cut transitions
- Pre-cached shadows, bokeh sprites, and resized assets for fast 24fps full-motion rendering.
"""
import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


# ---------------------------------------------------------------------------
# Smooth Motion Easing Functions
# ---------------------------------------------------------------------------
def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_sine(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ease_out_back(x: float, overshoot: float = 1.7) -> float:
    x = max(0.0, min(1.0, x))
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + overshoot * ((x - 1.0) ** 2)


class CameraState:
    """Continuous smooth camera state driving multi-layer parallax."""
    def __init__(self, zoom: float = 1.06, pan_x: float = 0.0, pan_y: float = 0.0, shake_y: float = 0.0):
        self.zoom = zoom
        self.pan_x = pan_x  # normalized -1..+1
        self.pan_y = pan_y  # normalized -1..+1
        self.shake_y = shake_y  # pixels


def smooth_camera(t: float, cut_t: float, cut_dur: float, mode: str = "dolly_in", shake_y: float = 0.0) -> CameraState:
    """Generate continuously moving, eased camera motion so the frame is NEVER static."""
    p = ease_in_out_sine(cut_t / max(0.2, cut_dur))
    # Subtle continuous handheld breathing float so even steady shots feel alive
    float_x = math.sin(t * 1.15) * 0.045
    float_y = math.cos(t * 0.95) * 0.032

    if mode == "dolly_in":
        z = 1.03 + 0.14 * p
        px = -0.10 + 0.20 * p + float_x
        py = 0.04 - 0.08 * p + float_y
    elif mode == "dolly_out":
        z = 1.19 - 0.14 * p
        px = 0.12 - 0.22 * p + float_x
        py = -0.05 + 0.08 * p + float_y
    elif mode == "pan_right":
        z = 1.10 + 0.04 * math.sin(p * math.pi)
        px = -0.28 + 0.56 * p + float_x
        py = float_y
    elif mode == "pan_left":
        z = 1.10 + 0.04 * math.sin(p * math.pi)
        px = 0.28 - 0.56 * p + float_x
        py = float_y
    elif mode == "closeup_rise":
        z = 1.14 + 0.10 * p
        px = float_x * 1.4
        py = 0.10 - 0.22 * p + float_y
    else:
        z = 1.06 + 0.08 * p
        px = float_x * 1.6
        py = float_y * 1.4

    return CameraState(zoom=z, pan_x=px, pan_y=py, shake_y=shake_y)


class AssetBank:
    """Loads and caches backgrounds, transparent sprites, soft shadows, bokeh orbs, and fonts."""
    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self._bgs = {}
        self._chars = {}
        self._fonts = {}
        self._shadow_base = self._make_shadow_sprite()
        self._bokeh_cache = {}
        self._sunburst = self._make_sunburst_overlay()

    def _make_shadow_sprite(self) -> Image.Image:
        im = Image.new("RGBA", (200, 48), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 6, 190, 42], fill=(40, 30, 20, 72))
        return im.filter(ImageFilter.GaussianBlur(radius=4))

    def _make_sunburst_overlay(self) -> Image.Image:
        """Soft rotating warm light-ray overlay for subtle living depth in sky."""
        sz = max(self.w, self.h)
        s = int(sz * 0.45)  # compact & fast to rotate
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = s // 2, s // 2
        r = s * 0.48
        for i in range(12):
            a0 = (i * 30.0) * math.pi / 180.0
            a1 = (i * 30.0 + 11.0) * math.pi / 180.0
            pts = [
                (cx, cy),
                (cx + math.cos(a0) * r, cy + math.sin(a0) * r),
                (cx + math.cos(a1) * r, cy + math.sin(a1) * r),
            ]
            d.polygon(pts, fill=(255, 252, 225, 24))
        return im

    def bokeh_orb(self, color: tuple, size: int) -> Image.Image:
        key = (color, size)
        if key not in self._bokeh_cache:
            im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            pad = max(2, size // 8)
            d.ellipse([pad, pad, size - pad, size - pad], fill=(color[0], color[1], color[2], 58), outline=(255, 255, 255, 115), width=max(1, size // 28))
            # Soft highlight dot inside bubble/bokeh
            hl = max(4, size // 5)
            d.ellipse([pad + hl // 2, pad + hl // 2, pad + hl * 2, pad + hl * 2], fill=(255, 255, 255, 130))
            self._bokeh_cache[key] = im.filter(ImageFilter.GaussianBlur(radius=max(1.0, size / 48.0)))
        return self._bokeh_cache[key]

    def font(self, size: int) -> ImageFont.FreeTypeFont:
        if size not in self._fonts:
            self._fonts[size] = load_font(size)
        return self._fonts[size]

    def bg_with_camera(self, name: str, cam: CameraState, t: float = 0.0, sun_rays: bool = True) -> Image.Image:
        """Return RGB background frame driven by continuous CameraState + subtle rotating light rays."""
        if name not in self._bgs:
            path = os.path.join(BGS_DIR, f"{name}.jpg")
            im = Image.open(path).convert("RGB")
            bw = int(self.w * 1.32)
            bh = int(self.h * 1.32)
            self._bgs[name] = im.resize((bw, bh), Image.Resampling.LANCZOS)

        base = self._bgs[name]
        bw, bh = base.size
        s = max(1.02, min(1.30, cam.zoom))
        crop_w = int(bw / s)
        crop_h = int(bh / s)
        cx = bw / 2.0 + cam.pan_x * (bw - crop_w) * 0.45
        cy = bh / 2.0 + cam.pan_y * (bh - crop_h) * 0.45 + cam.shake_y * 0.6
        x0 = int(max(0, min(bw - crop_w, cx - crop_w / 2.0)))
        y0 = int(max(0, min(bh - crop_h, cy - crop_h / 2.0)))
        frame = base.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((self.w, self.h), Image.Resampling.BILINEAR)

        if sun_rays:
            rot = self._sunburst.rotate((t * 9.0) % 360.0, resample=Image.Resampling.NEAREST)
            rw, rh = rot.size
            # Parallax shift at 0.35x camera speed in upper sky
            rx = int(self.w * 0.5 - rw * 0.5 - cam.pan_x * self.w * 0.06)
            ry = int(self.h * 0.16 - rh * 0.5 - cam.pan_y * self.h * 0.04)
            frame.paste(rot, (rx, ry), rot)

        return frame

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
    bank: AssetBank = None,
    cam: CameraState = None,
    parallax: float = 1.4,
    alpha_scale: float = 1.0,
):
    """Draw a transparent character/prop with parallax depth offset, squash-stretch, rotation, and fast cached shadow."""
    w, h = canvas.size
    if cam is not None:
        # Depth parallax relative to midground (1.0)
        rel = parallax - 1.0
        cx = cx - cam.pan_x * w * 0.16 * rel
        cy = cy - cam.pan_y * h * 0.12 * rel + cam.shake_y * (0.4 + 0.6 * rel)
        # Subtle camera-zoom depth scaling
        height_px = height_px * (1.0 + (cam.zoom - 1.08) * 0.55 * parallax)

    sw, sh = sprite.size
    aspect = sw / max(1, sh)
    th = max(8, int(round(height_px * squash_y)))
    tw = max(8, int(round(height_px * aspect * abs(squash_x))))

    im = sprite.resize((tw, th), Image.Resampling.BILINEAR)
    if flip_x or squash_x < 0:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if abs(angle_deg) > 0.4:
        im = im.rotate(angle_deg, resample=Image.Resampling.BILINEAR, expand=True)
    if alpha_scale < 0.98:
        a = im.getchannel("A").point(lambda v: int(v * alpha_scale))
        im.putalpha(a)

    iw, ih = im.size
    px = int(round(cx - iw / 2.0))
    py = int(round(cy - ih)) if anchor == "bottom" else int(round(cy - ih / 2.0))

    if draw_shadow and anchor == "bottom" and bank is not None:
        sh_w = max(20, int(tw * 0.64))
        sh_h = max(8, int(sh_w * 0.20))
        sh_im = bank._shadow_base.resize((sh_w, sh_h), Image.Resampling.BILINEAR)
        canvas.paste(sh_im, (int(cx - sh_w / 2), int(cy - sh_h * 0.45)), sh_im)

    canvas.paste(im, (px, py), im)


def draw_parallax_floating_layer(
    canvas: Image.Image,
    bank: AssetBank,
    cam: CameraState,
    t: float,
    prop_names: list,
    layer: str = "back",
    seed: int = 1,
    palette: list = None,
):
    """Draw continuously floating, orbiting, rotating props + soft bokeh orbs for rich 3D depth parallax.
    layer='back': mid-far floating objects behind hero (parallax 1.15x, smaller, soft)
    layer='front': foreground bokeh & big fast-drifting objects in front of hero (parallax 2.15x!)
    """
    w, h = canvas.size
    if palette is None:
        palette = [(255, 110, 130), (90, 195, 255), (255, 220, 85), (105, 225, 135)]

    rng = np.random.default_rng(seed + (100 if layer == "front" else 0))

    if layer == "back":
        # 5 soft drifting mid-far props & glowing bubbles
        for i in range(4):
            bx = (rng.uniform(0.08, 0.92) + math.sin(t * 0.45 + i * 1.7) * 0.06) * w
            by = (rng.uniform(0.22, 0.62) + math.cos(t * 0.65 + i * 2.1) * 0.05) * h
            pname = prop_names[i % len(prop_names)]
            sz = h * rng.uniform(0.09, 0.13)
            ang = math.sin(t * 1.6 + i) * 22.0 + t * (14.0 if i % 2 == 0 else -14.0)
            paste_sprite(
                canvas, bank.char(pname), bx, by, sz,
                angle_deg=ang, anchor="center", draw_shadow=False,
                cam=cam, parallax=1.18, alpha_scale=0.82,
            )
    else:
        # Foreground fast-parallax bokeh orbs + 2 large edge-framing rotating props!
        for i in range(6):
            ox = ((rng.uniform(0.0, 1.0) + t * rng.uniform(0.025, 0.055) * (1 if i % 2 == 0 else -1)) % 1.2 - 0.1) * w
            oy = ((rng.uniform(0.0, 1.0) - t * rng.uniform(0.04, 0.08)) % 1.2 - 0.1) * h
            # Strong foreground parallax shift (2.15x)
            ox -= cam.pan_x * w * 0.26
            oy -= cam.pan_y * h * 0.18
            sz = int(h * rng.uniform(0.045, 0.095))
            orb = bank.bokeh_orb(palette[i % len(palette)], sz)
            canvas.paste(orb, (int(ox - sz / 2), int(oy - sz / 2)), orb)

        # 2 edge-framing rotating foreground props (left & right corners) that sweep with parallax!
        for side_idx, base_x in enumerate([0.07, 0.93]):
            fx = base_x * w + math.sin(t * 1.3 + side_idx * 3.1) * w * 0.035
            fy = (0.82 if side_idx == 0 else 0.78) * h + math.cos(t * 1.5 + side_idx * 2.0) * h * 0.045
            pname = prop_names[side_idx % len(prop_names)]
            sz = h * 0.145
            ang = math.sin(t * 2.1 + side_idx) * 24.0
            paste_sprite(
                canvas, bank.char(pname), fx, fy, sz,
                angle_deg=ang, anchor="center", draw_shadow=False,
                cam=cam, parallax=2.20, alpha_scale=0.92,
            )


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
    t: float = 0.0,
    cut_t: float = 1.0,
):
    """Draw a lively floating kids-TV pill badge with elastic pop-in entrance & gentle continuous float."""
    if scale <= 0.05 or not text:
        return
    # Elastic pop-in during first 0.35s of cut + subtle continuous float
    pop = ease_out_back(min(1.0, cut_t / 0.32)) if cut_t < 0.35 else 1.0
    eff_scale = max(0.25, scale * pop)
    float_y = math.sin(t * 3.8) * 5.0
    cy = cy + float_y

    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x = int(38 * eff_scale)
    pad_y = int(18 * eff_scale)
    bw = int(tw + pad_x * 2)
    bh = int(th + pad_y * 2)
    x0 = int(cx - bw / 2)
    y0 = int(cy - bh / 2)
    x1 = x0 + bw
    y1 = y0 + bh
    radius = bh // 2

    # Drop shadow
    draw.rounded_rectangle([x0 + 5, y0 + 7, x1 + 5, y1 + 7], radius=radius, fill=(28, 28, 48))
    # Main pill
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=bg_color, outline=border_color, width=max(3, int(6 * eff_scale)))

    tx = cx - tw / 2 - bbox[0]
    ty = cy - th / 2 - bbox[1]
    draw.text((tx, ty), text, font=font, fill=text_color, stroke_width=3, stroke_fill=(45, 30, 20))


def draw_confetti_and_sparkles(canvas: Image.Image, t: float, seed: int = 1, count: int = 22, palette=None, cam: CameraState = None):
    """Draw lively parallax-shifted floating confetti dots and spinning 4-point sparkles."""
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
    xs = rng.uniform(0.04, 0.96, count) * w
    ys0 = rng.uniform(0.0, 1.0, count) * h
    speeds = rng.uniform(75.0, 190.0, count) * (h / 1080.0)
    sizes = rng.uniform(8.0, 18.0, count) * (h / 1080.0)
    phases = rng.uniform(0.0, 2 * math.pi, count)
    px_off = (-cam.pan_x * w * 0.18) if cam is not None else 0.0
    py_off = (-cam.pan_y * h * 0.12) if cam is not None else 0.0

    for i in range(count):
        col = palette[i % len(palette)]
        x = (xs[i] + math.sin(t * 2.4 + phases[i]) * 30.0 * (w / 1080.0) + px_off) % (w + 40) - 20
        y = (ys0[i] + t * speeds[i] + py_off) % (h + 50) - 25
        sz = sizes[i] * (0.72 + 0.38 * math.sin(t * 6.5 + phases[i]))
        if i % 3 == 0:
            pts = [
                (x, y - sz), (x + sz * 0.30, y - sz * 0.30),
                (x + sz, y), (x + sz * 0.30, y + sz * 0.30),
                (x, y + sz), (x - sz * 0.30, y + sz * 0.30),
                (x - sz, y), (x - sz * 0.30, y - sz * 0.30),
            ]
            draw.polygon(pts, fill=(255, 252, 215), outline=col)
        else:
            draw.ellipse([x - sz * 0.55, y - sz * 0.55, x + sz * 0.55, y + sz * 0.55], fill=col, outline=(255, 255, 255), width=2)


def draw_stomp_burst(canvas: Image.Image, cx: float, cy: float, progress: float, color=(255, 80, 80), cam: CameraState = None):
    """Expanding cartoon impact ring when character stomps."""
    if progress < 0.0 or progress > 1.0:
        return
    w, h = canvas.size
    if cam is not None:
        cx -= cam.pan_x * w * 0.16 * 0.4
        cy -= cam.pan_y * h * 0.12 * 0.4
    s = h / 1080.0
    draw = ImageDraw.Draw(canvas)
    rx = int((45 + progress * 200) * s)
    ry = int((16 + progress * 58) * s)
    width = max(2, int((1.0 - progress) * 12 * s))
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=width)
    draw.ellipse([cx - rx * 0.68, cy - ry * 0.68, cx + rx * 0.68, cy + ry * 0.68], outline=(255, 240, 140), width=max(2, width - 2))


def apply_cut_transition(canvas: Image.Image, cut_t: float, trans_dur: float = 0.22, accent_color=(255, 255, 255)):
    """Keep cut transitions clean and unobstructed; smooth eased camera & elastic badge drive scene flow."""
    return


class VideoPipeWriter:
    """Streams RGB24 PIL frames directly into ffmpeg alongside a WAV audio track."""
    def __init__(self, out_mp4: str, audio_wav: str, width: int, height: int, fps: int = 24, crf: int = 21, maxrate: str = None):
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
