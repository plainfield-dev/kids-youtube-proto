#!/usr/bin/env python3
"""Copy generated assets into repo and cleanly remove pure white backgrounds using edge flood-fill."""
import glob
import os
import shutil
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/137c33fd-ed64-4239-93d6-b20d75380ae6"
REPO_DIR = "/home/antigravity/plainfield-dev/kids-youtube-proto"
CHARS_DIR = os.path.join(REPO_DIR, "assets", "chars")
BGS_DIR = os.path.join(REPO_DIR, "assets", "bgs")

CHAR_PREFIXES = [
    "mimi_happy_wave",
    "mimi_stomp_red",
    "mimi_jump_blue",
    "mimi_clap_yellow",
    "mimi_spin_green",
    "mimi_surprised_excited",
    "bobo_happy_wave",
    "bobo_dance_excited",
    "animal_puppy",
    "animal_frog",
    "animal_bird",
    "prop_red_apple",
    "prop_yellow_star",
    "prop_green_leaf",
    "prop_blue_balloon",
]

BG_PREFIXES = [
    "bg_park_rainbow_v",
    "bg_red_apples_v",
    "bg_blue_sky_v",
    "bg_yellow_sun_v",
    "bg_green_meadow_v",
    "bg_park_rainbow_h",
    "bg_red_world_h",
    "bg_blue_world_h",
    "bg_yellow_world_h",
    "bg_green_world_h",
    "bg_numbers_meadow_h",
    "bg_animals_farm_h",
    "bg_body_stage_h",
]


def find_latest(prefix: str) -> str:
    matches = sorted(glob.glob(os.path.join(ARTIFACT_DIR, f"{prefix}_*.jpg")))
    if not matches:
        matches = sorted(glob.glob(os.path.join(ARTIFACT_DIR, f"{prefix}_*.png")))
    if not matches:
        raise FileNotFoundError(f"Asset not found for prefix: {prefix}")
    return matches[-1]


def remove_white_bg_floodfill(img_path: str, out_path: str, threshold: int = 238) -> None:
    """Remove exterior white background via BFS flood-fill from image borders, preserving interior whites."""
    im = Image.open(img_path).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    h, w, _ = arr.shape

    # Determine near-white pixels (high R, G, B and low saturation)
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    is_white = (min_c >= threshold) & ((max_c - min_c) <= 22)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    # Seed from all 4 edges
    for x in range(w):
        if is_white[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_white[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_white[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_white[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    # BFS 4-connected
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Create soft alpha mask: 0 for background, 255 for foreground
    alpha = np.where(visited, 0, 255).astype(np.uint8)

    # Soften 1-2px fringe pixels adjacent to background that are bright/whitish
    bg_dilated = np.zeros_like(visited)
    bg_dilated[1:, :] |= visited[:-1, :]
    bg_dilated[:-1, :] |= visited[1:, :]
    bg_dilated[:, 1:] |= visited[:, :-1]
    bg_dilated[:, :-1] |= visited[:, 1:]
    fringe = bg_dilated & (~visited) & (min_c >= 210) & ((max_c - min_c) <= 35)
    alpha[fringe] = np.clip((255 - min_c[fringe]) * 5, 0, 180).astype(np.uint8)

    # Slight smooth on alpha for clean edges
    alpha_im = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.6))
    arr[:, :, 3] = np.array(alpha_im, dtype=np.uint8)

    out_im = Image.fromarray(arr, mode="RGBA")
    # Crop tightly to non-transparent bounding box with small padding
    bbox = out_im.getbbox()
    if bbox:
        pad = 8
        x0 = max(0, bbox[0] - pad)
        y0 = max(0, bbox[1] - pad)
        x1 = min(w, bbox[2] + pad)
        y1 = min(h, bbox[3] + pad)
        out_im = out_im.crop((x0, y0, x1, y1))

    out_im.save(out_path, "PNG")
    print(f"CHAR OK: {os.path.basename(out_path)} -> {out_im.size}")


def main():
    os.makedirs(CHARS_DIR, exist_ok=True)
    os.makedirs(BGS_DIR, exist_ok=True)

    for prefix in CHAR_PREFIXES:
        src = find_latest(prefix)
        out = os.path.join(CHARS_DIR, f"{prefix}.png")
        remove_white_bg_floodfill(src, out)

    for prefix in BG_PREFIXES:
        src = find_latest(prefix)
        out = os.path.join(BGS_DIR, f"{prefix}.jpg")
        shutil.copy2(src, out)
        im = Image.open(out)
        print(f"BG OK: {os.path.basename(out)} -> {im.size}")


if __name__ == "__main__":
    main()
