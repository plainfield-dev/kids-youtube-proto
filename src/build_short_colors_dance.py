#!/usr/bin/env python3
"""Build Video 1: Colors Dance v2 (Vertical Short 1080x1920, ~41s, 24fps)."""
import math
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from audio_engine import (
    AudioMixer,
    render_bgm_midi,
    sing_word_on_notes,
    sfx_stomp,
    sfx_jump,
    sfx_clap,
    sfx_spin,
    sfx_sparkle,
    sfx_pop,
    sfx_fanfare,
)
from video_engine import (
    AssetBank,
    VideoPipeWriter,
    paste_sprite,
    draw_pop_badge,
    draw_confetti_and_sparkles,
    draw_stomp_burst,
)

REPO_DIR = "/home/antigravity/plainfield-dev/kids-youtube-proto"
OUT_WAV = os.path.join(REPO_DIR, "audio", "short_colors_dance_v2.wav")
OUT_MP4 = os.path.join(REPO_DIR, "output", "01_colors_dance_v2_short.mp4")

W, H = 1080, 1920
FPS = 24
BPM = 128.0
BEAT = 60.0 / BPM          # 0.46875s
BAR = BEAT * 4.0           # 1.875s
TOTAL_BARS = 22
TOTAL_SEC = TOTAL_BARS * BAR  # 41.25s


def build_audio():
    print("[Short] Building real-instrument BGM + bright singing vocals + SFX...")
    chords = [
        # Intro (Bars 0-1)
        "C", "G",
        # Red / Stomp (Bars 2-5)
        "C", "F", "G", "C",
        # Blue / Jump (Bars 6-9)
        "C", "G", "Am", "F",
        # Yellow / Clap (Bars 10-13)
        "F", "C", "G", "C",
        # Green / Spin (Bars 14-17)
        "Am", "F", "G", "C",
        # Grand Finale key-up to D major! (Bars 18-21)
        "D", "G", "A", "D",
    ]

    # Singing lyrics: (bar, beat_in_bar, text, [midi_notes], dur_beats, harmony_semi)
    sing_events = [
        # Intro
        (0, 0.5, "Colors!", [72, 76], 1.5, 0),
        (0, 2.2, "Dance!", [79], 1.3, 4),
        (1, 0.5, "Let's", [76], 0.8, 0),
        (1, 1.4, "go!", [79], 1.1, 4),
        (1, 2.7, "Yay!", [84], 1.1, 4),

        # RED / STOMP (Bars 2-5)
        (2, 0.0, "Red!", [79], 0.85, 0),
        (2, 1.0, "Red!", [76], 0.85, 0),
        (2, 2.0, "Stomp!", [72], 0.85, 0),
        (2, 3.0, "Stomp!", [72], 0.85, 0),
        (3, 0.0, "Red", [76], 0.7, 0),
        (3, 0.8, "boots", [79], 0.8, 0),
        (3, 1.8, "stomp!", [81, 79], 1.1, 4),
        (3, 3.0, "Yeah!", [84], 0.9, 4),
        (4, 0.0, "Stomp,", [79], 0.85, 0),
        (4, 1.0, "stomp,", [76], 0.85, 0),
        (4, 2.0, "stomp!", [74, 72], 1.0, 0),
        (4, 3.1, "Red!", [79], 0.85, 4),
        (5, 0.0, "Boom,", [72], 0.8, 0),
        (5, 1.0, "boom,", [76], 0.8, 0),
        (5, 2.0, "stomp!", [79], 1.5, 4),

        # BLUE / JUMP (Bars 6-9)
        (6, 0.0, "Blue!", [79], 0.85, 0),
        (6, 1.0, "Blue!", [81], 0.85, 0),
        (6, 2.0, "Jump!", [84], 0.85, 4),
        (6, 3.0, "High!", [84], 0.85, 4),
        (7, 0.0, "Up", [81], 0.7, 0),
        (7, 0.8, "in", [79], 0.6, 0),
        (7, 1.5, "the", [76], 0.5, 0),
        (7, 2.1, "sky!", [79, 84], 1.5, 4),
        (8, 0.0, "Jump,", [84], 0.85, 0),
        (8, 1.0, "jump,", [81], 0.85, 0),
        (8, 2.0, "jump!", [79], 0.95, 0),
        (8, 3.1, "Blue!", [76], 0.85, 4),
        (9, 0.0, "Boing,", [79], 0.8, 0),
        (9, 1.0, "boing,", [81], 0.8, 0),
        (9, 2.0, "yay!", [84], 1.5, 4),

        # YELLOW / CLAP (Bars 10-13)
        (10, 0.0, "Yellow!", [81, 79], 1.3, 0),
        (10, 2.0, "Clap!", [76], 0.85, 0),
        (10, 3.0, "Clap!", [76], 0.85, 0),
        (11, 0.0, "Sunny", [77, 79], 1.1, 0),
        (11, 1.3, "bright!", [81], 1.1, 4),
        (11, 2.6, "Clap!", [84], 1.1, 4),
        (12, 0.0, "Clap,", [79], 0.85, 0),
        (12, 1.0, "clap,", [81], 0.85, 0),
        (12, 2.0, "clap!", [79], 0.9, 0),
        (12, 3.0, "Yellow!", [76, 74], 0.95, 0),
        (13, 0.0, "Happy", [72, 76], 1.2, 0),
        (13, 1.5, "stars!", [79], 1.6, 4),

        # GREEN / SPIN (Bars 14-17)
        (14, 0.0, "Green!", [81], 0.85, 0),
        (14, 1.0, "Green!", [79], 0.85, 0),
        (14, 2.0, "Spin!", [76], 0.9, 0),
        (14, 3.0, "Round!", [79], 0.9, 4),
        (15, 0.0, "Twirl", [81], 0.85, 0),
        (15, 1.0, "around!", [84, 83], 1.4, 4),
        (15, 2.6, "Whee!", [81], 1.2, 4),
        (16, 0.0, "Spin,", [79], 0.85, 0),
        (16, 1.0, "spin,", [76], 0.85, 0),
        (16, 2.0, "spin!", [79], 0.9, 0),
        (16, 3.0, "Green!", [81], 0.9, 4),
        (17, 0.0, "Whoosh!", [84], 1.2, 4),
        (17, 1.5, "So", [83], 0.7, 0),
        (17, 2.3, "fun!", [79], 1.4, 4),

        # GRAND FINALE (Key-up to D major! Bars 18-21)
        (18, 0.0, "Red stomp!", [81, 78], 1.7, 4),
        (18, 2.0, "Blue jump!", [83, 86], 1.7, 4),
        (19, 0.0, "Yellow clap!", [81, 83, 86], 1.8, 4),
        (19, 2.0, "Green spin!", [88, 86], 1.7, 4),
        (20, 0.0, "Dance", [86], 0.85, 4),
        (20, 1.0, "with", [85], 0.8, 0),
        (20, 2.0, "me!", [83], 0.9, 4),
        (20, 3.0, "Yay!", [86], 0.95, 4),
        (21, 0.0, "Good", [81], 0.85, 4),
        (21, 1.0, "job!", [86], 1.2, 4),
        (21, 2.4, "Bye!", [86], 1.3, 4),
    ]

    # Melody reinforcement for marimba/glockenspiel
    melody_midi = []
    for bar, b_in, _txt, notes, dur_b, _h in sing_events:
        abs_b = bar * 4.0 + b_in
        step = dur_b / len(notes)
        for ni, mn in enumerate(notes):
            melody_midi.append((abs_b + ni * step, step, mn - 12, 62))

    bgm = render_bgm_midi(BPM, chords, melody_notes=melody_midi, finale_start_bar=18, style="ukulele_pop")
    mixer = AudioMixer(TOTAL_SEC + 0.5)
    mixer.add_stereo(bgm, 0.0, gain=0.48)

    # Mix singing vocals
    for bar, b_in, txt, notes, dur_b, harm in sing_events:
        start_s = (bar * 4.0 + b_in) * BEAT
        wav = sing_word_on_notes(
            txt,
            notes,
            target_dur=dur_b * BEAT,
            voice="en-US-AnaNeural",
            double_track=True,
            harmony_semitones=harm,
        )
        mixer.add_mono(wav, start_s, gain=0.95, pan=0.0)

    # Mix playful SFX synchronized to dance actions
    stomp_s = sfx_stomp()
    jump_s = sfx_jump()
    clap_s = sfx_clap()
    spin_s = sfx_spin()
    sparkle_s = sfx_sparkle()
    pop_s = sfx_pop()
    fanfare_s = sfx_fanfare()

    mixer.add_mono(fanfare_s, 0.05, gain=0.55)
    mixer.add_mono(sparkle_s, 1.85, gain=0.50)

    # Red Stomp SFX
    for b in [2 * 4 + 2.0, 2 * 4 + 3.0, 3 * 4 + 2.0, 4 * 4 + 0.0, 4 * 4 + 1.0, 4 * 4 + 2.0, 5 * 4 + 0.0, 5 * 4 + 1.0, 5 * 4 + 2.0]:
        mixer.add_mono(stomp_s, b * BEAT, gain=0.82)
    mixer.add_mono(sparkle_s, 6 * BAR - 0.25, gain=0.48)

    # Blue Jump SFX
    for b in [6 * 4 + 2.0, 6 * 4 + 3.0, 7 * 4 + 2.0, 8 * 4 + 0.0, 8 * 4 + 1.0, 8 * 4 + 2.0, 9 * 4 + 0.0, 9 * 4 + 1.0]:
        mixer.add_mono(jump_s, b * BEAT, gain=0.72)
    mixer.add_mono(pop_s, (7 * 4 + 0.5) * BEAT, gain=0.65)
    mixer.add_mono(pop_s, (8 * 4 + 3.0) * BEAT, gain=0.65)
    mixer.add_mono(sparkle_s, 10 * BAR - 0.25, gain=0.48)

    # Yellow Clap SFX
    for b in [10 * 4 + 2.0, 10 * 4 + 3.0, 11 * 4 + 2.6, 12 * 4 + 0.0, 12 * 4 + 1.0, 12 * 4 + 2.0, 13 * 4 + 1.5]:
        mixer.add_mono(clap_s, b * BEAT, gain=0.85)
    mixer.add_mono(sparkle_s, (11 * 4 + 1.3) * BEAT, gain=0.50)
    mixer.add_mono(sparkle_s, 14 * BAR - 0.25, gain=0.48)

    # Green Spin SFX
    for b in [14 * 4 + 2.0, 15 * 4 + 1.0, 16 * 4 + 0.0, 16 * 4 + 2.0, 17 * 4 + 0.0]:
        mixer.add_mono(spin_s, b * BEAT, gain=0.72)
    mixer.add_mono(sparkle_s, 18 * BAR - 0.25, gain=0.58)

    # Finale medley SFX
    mixer.add_mono(stomp_s, (18 * 4 + 0.5) * BEAT, gain=0.82)
    mixer.add_mono(jump_s, (18 * 4 + 2.5) * BEAT, gain=0.75)
    mixer.add_mono(clap_s, (19 * 4 + 0.8) * BEAT, gain=0.85)
    mixer.add_mono(spin_s, (19 * 4 + 2.5) * BEAT, gain=0.75)
    mixer.add_mono(fanfare_s, (20 * 4 + 2.8) * BEAT, gain=0.65)
    mixer.add_mono(sparkle_s, (21 * 4 + 1.0) * BEAT, gain=0.60)

    mixer.save_wav(OUT_WAV)


def render_video():
    print("[Short] Rendering 1080x1920 vertical animation at 24fps...")
    bank = AssetBank(W, H)
    writer = VideoPipeWriter(OUT_MP4, OUT_WAV, W, H, fps=FPS, crf=21)
    total_frames = int(round(TOTAL_SEC * FPS))

    f_big = bank.font(104)
    f_sub = bank.font(74)

    for fi in range(total_frames):
        t = fi / FPS
        bar = t / BAR
        beat = t / BEAT
        beat_phase = beat % 1.0

        # Determine section & sub-cut (every <= 2.5s so no shot lasts >= 3s!)
        if bar < 2.0:
            # INTRO (0..3.75s) -> 2 cuts of 1.875s
            sub = 0 if bar < 1.0 else 1
            local_t = t - sub * BAR
            if sub == 0:
                bg = bank.bg("bg_park_rainbow_v", scale=1.02 + 0.08 * (local_t / BAR), pan_y=-0.05)
                bounce = abs(math.sin(beat * math.pi)) * 45
                paste_sprite(bg, bank.char("mimi_happy_wave"), W * 0.5, H * 0.78 - bounce, 720,
                             squash_x=1.0 + 0.05 * math.sin(beat * math.pi * 2),
                             squash_y=1.0 - 0.05 * math.sin(beat * math.pi * 2),
                             angle_deg=math.sin(beat * math.pi) * 6)
                draw_pop_badge(bg, "COLORS DANCE!", W * 0.5, 270, f_big, (255, 86, 120))
            else:
                # Close-up excited Mimi!
                bg = bank.bg("bg_park_rainbow_v", scale=1.18, pan_y=-0.15)
                pop_sc = 1.0 + 0.08 * math.sin(local_t * 10)
                paste_sprite(bg, bank.char("mimi_surprised_excited"), W * 0.5, H * 0.84, 900 * pop_sc,
                             angle_deg=math.sin(local_t * 8) * 5)
                draw_pop_badge(bg, "LET'S GO!", W * 0.5, 250, f_big, (255, 168, 38))
            draw_confetti_and_sparkles(bg, t, seed=10, count=26)

        elif bar < 6.0:
            # RED / STOMP (3.75s..11.25s) -> 3 distinct cuts (~2.5s each)
            sec_t = t - 2.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            stomp_hit = math.exp(-beat_phase * 8.0)
            shake_y = stomp_hit * 24.0 * math.sin(beat_phase * 30.0)
            flip = (int(beat) % 2 == 1)

            if cut == 0:
                bg = bank.bg("bg_red_apples_v", scale=1.04 + 0.05 * stomp_hit, pan_y=shake_y / 800.0)
                paste_sprite(bg, bank.char("prop_red_apple"), W * 0.18, H * 0.44 - abs(math.sin(beat * math.pi)) * 45, 210, anchor="center", draw_shadow=False, angle_deg=-12 + 12 * math.sin(t * 4))
                paste_sprite(bg, bank.char("prop_red_apple"), W * 0.82, H * 0.42 - abs(math.cos(beat * math.pi)) * 45, 210, anchor="center", draw_shadow=False, angle_deg=12 - 12 * math.sin(t * 4))
                draw_stomp_burst(bg, W * 0.5, H * 0.80, beat_phase, (255, 65, 65))
                paste_sprite(bg, bank.char("mimi_stomp_red"), W * 0.5, H * 0.80 - (1 - stomp_hit) * 35, 760,
                             squash_x=1.0 + 0.16 * stomp_hit, squash_y=1.0 - 0.14 * stomp_hit, flip_x=flip)
            elif cut == 1:
                # Big close-up angle!
                bg = bank.bg("bg_red_apples_v", scale=1.20, pan_x=0.15, pan_y=0.10 + shake_y / 700.0)
                draw_stomp_burst(bg, W * 0.5, H * 0.86, beat_phase, (255, 50, 50))
                paste_sprite(bg, bank.char("mimi_stomp_red"), W * 0.5, H * 0.86 - (1 - stomp_hit) * 28, 960,
                             squash_x=1.0 + 0.18 * stomp_hit, squash_y=1.0 - 0.15 * stomp_hit, flip_x=flip, angle_deg=(-8 if flip else 8) * stomp_hit)
                paste_sprite(bg, bank.char("prop_red_apple"), W * 0.84, H * 0.30, 230, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 6) * 18)
            else:
                # Wide playful side-to-side stomp with 3 bouncing apples
                bg = bank.bg("bg_red_apples_v", scale=1.06, pan_x=-0.12)
                mx = W * 0.5 + math.sin(sec_t * 2.5) * 130
                draw_stomp_burst(bg, mx, H * 0.80, beat_phase, (255, 65, 65))
                paste_sprite(bg, bank.char("mimi_stomp_red"), mx, H * 0.80 - (1 - stomp_hit) * 35, 780,
                             squash_x=1.0 + 0.15 * stomp_hit, squash_y=1.0 - 0.12 * stomp_hit, flip_x=flip)
                for ai in range(3):
                    ax = W * (0.2 + 0.3 * ai)
                    ay = H * 0.38 - abs(math.sin((beat + ai * 0.35) * math.pi)) * 70
                    paste_sprite(bg, bank.char("prop_red_apple"), ax, ay, 180, anchor="center", draw_shadow=False)

            draw_pop_badge(bg, "RED!", W * 0.5, 220, f_big, (238, 56, 56))
            draw_pop_badge(bg, "STOMP! STOMP!", W * 0.5, 365, f_sub, (255, 118, 66), scale=0.92 + 0.08 * stomp_hit)
            draw_confetti_and_sparkles(bg, t, seed=20, count=18, palette=[(255, 65, 65), (255, 195, 80), (255, 120, 120)])

        elif bar < 10.0:
            # BLUE / JUMP (11.25s..18.75s) -> 3 distinct cuts (~2.5s each)
            sec_t = t - 6.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            jump_arc = abs(math.sin(beat * math.pi))  # 0 on ground, 1 at peak
            stretch_y = 0.88 + 0.24 * jump_arc
            stretch_x = 1.12 - 0.18 * jump_arc

            if cut == 0:
                bg = bank.bg("bg_blue_sky_v", scale=1.03, pan_y=-0.12 * jump_arc)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.20, H * 0.36 + math.sin(t * 3) * 35, 260, anchor="center", draw_shadow=False)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.82, H * 0.42 + math.cos(t * 2.7) * 35, 240, anchor="center", draw_shadow=False)
                paste_sprite(bg, bank.char("mimi_jump_blue"), W * 0.5, H * 0.82 - jump_arc * 310, 740,
                             squash_x=stretch_x, squash_y=stretch_y, angle_deg=math.sin(beat * math.pi) * 8)
            elif cut == 1:
                # High-sky camera angle! Big joyful zoom in air
                bg = bank.bg("bg_blue_sky_v", scale=1.18, pan_y=-0.35)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.16, H * 0.28 + math.sin(t * 4) * 30, 290, anchor="center", draw_shadow=False)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.84, H * 0.32 + math.cos(t * 3.5) * 30, 290, anchor="center", draw_shadow=False)
                paste_sprite(bg, bank.char("mimi_jump_blue"), W * 0.5, H * 0.82 - jump_arc * 240, 920,
                             squash_x=stretch_x, squash_y=stretch_y, flip_x=(int(beat) % 2 == 1))
            else:
                # Excited landing + huge jump finale
                bg = bank.bg("bg_blue_sky_v", scale=1.08 + 0.08 * jump_arc, pan_x=0.10)
                pose = "mimi_surprised_excited" if sec_t > 6.3 else "mimi_jump_blue"
                paste_sprite(bg, bank.char(pose), W * 0.5, H * 0.82 - jump_arc * 280, 820,
                             squash_x=stretch_x, squash_y=stretch_y)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.25, H * 0.45 - jump_arc * 80, 230, anchor="center", draw_shadow=False)
                paste_sprite(bg, bank.char("prop_blue_balloon"), W * 0.75, H * 0.45 - jump_arc * 80, 230, anchor="center", draw_shadow=False)

            draw_pop_badge(bg, "BLUE!", W * 0.5, 220, f_big, (38, 152, 245))
            draw_pop_badge(bg, "JUMP! JUMP!", W * 0.5, 365, f_sub, (72, 198, 255), scale=0.92 + 0.08 * jump_arc)
            draw_confetti_and_sparkles(bg, t, seed=30, count=20, palette=[(56, 182, 255), (160, 230, 255), (255, 255, 255)])

        elif bar < 14.0:
            # YELLOW / CLAP (18.75s..26.25s) -> 3 distinct cuts (~2.5s each)
            sec_t = t - 10.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            clap_pop = math.exp(-beat_phase * 9.0)

            if cut == 0:
                bg = bank.bg("bg_yellow_sun_v", scale=1.04 + 0.04 * clap_pop)
                paste_sprite(bg, bank.char("prop_yellow_star"), W * 0.20, H * 0.42, 220 * (1 + 0.18 * clap_pop), anchor="center", draw_shadow=False, angle_deg=math.sin(t * 5) * 20)
                paste_sprite(bg, bank.char("prop_yellow_star"), W * 0.80, H * 0.42, 220 * (1 + 0.18 * clap_pop), anchor="center", draw_shadow=False, angle_deg=-math.sin(t * 5) * 20)
                paste_sprite(bg, bank.char("mimi_clap_yellow"), W * 0.5, H * 0.82, 760 * (1 + 0.07 * clap_pop),
                             angle_deg=math.sin(beat * math.pi) * 9)
            elif cut == 1:
                # Close-up radiant clap!
                bg = bank.bg("bg_yellow_sun_v", scale=1.20, pan_y=-0.10)
                paste_sprite(bg, bank.char("mimi_clap_yellow"), W * 0.5, H * 0.88, 960 * (1 + 0.08 * clap_pop),
                             flip_x=(int(beat) % 2 == 1), angle_deg=math.sin(beat * math.pi) * 7)
                paste_sprite(bg, bank.char("prop_yellow_star"), W * 0.17, H * 0.55, 240 * (1 + 0.2 * clap_pop), anchor="center", draw_shadow=False, angle_deg=t * 90)
                paste_sprite(bg, bank.char("prop_yellow_star"), W * 0.83, H * 0.55, 240 * (1 + 0.2 * clap_pop), anchor="center", draw_shadow=False, angle_deg=-t * 90)
            else:
                # Dancing side to side with 3 spinning stars
                bg = bank.bg("bg_yellow_sun_v", scale=1.08, pan_x=math.sin(sec_t * 2) * 0.12)
                mx = W * 0.5 + math.sin(beat * math.pi * 0.5) * 140
                paste_sprite(bg, bank.char("mimi_clap_yellow"), mx, H * 0.82 - clap_pop * 35, 800,
                             flip_x=(math.cos(beat * math.pi * 0.5) < 0), angle_deg=math.sin(beat * math.pi) * 10)
                for si in range(3):
                    sx = W * (0.2 + 0.3 * si)
                    sy = H * 0.36 + math.sin(t * 4 + si) * 35
                    paste_sprite(bg, bank.char("prop_yellow_star"), sx, sy, 185 * (1 + 0.15 * clap_pop), anchor="center", draw_shadow=False, angle_deg=t * 70 * (1 if si % 2 == 0 else -1))

            draw_pop_badge(bg, "YELLOW!", W * 0.5, 220, f_big, (245, 184, 22))
            draw_pop_badge(bg, "CLAP! CLAP!", W * 0.5, 365, f_sub, (255, 146, 43), scale=0.92 + 0.08 * clap_pop)
            draw_confetti_and_sparkles(bg, t, seed=40, count=22, palette=[(255, 212, 59), (255, 169, 77), (255, 245, 180)])

        elif bar < 18.0:
            # GREEN / SPIN (26.25s..33.75s) -> 3 distinct cuts (~2.5s each)
            sec_t = t - 14.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            # 3D-like twirl effect: smooth horizontal scale cosine with minimum thickness
            twirl_cos = math.cos(sec_t * math.pi * 2.2)
            spin_sx = math.copysign(max(0.28, abs(twirl_cos)), twirl_cos)
            tilt = math.sin(sec_t * math.pi * 2.2) * 14.0

            if cut == 0:
                bg = bank.bg("bg_green_meadow_v", scale=1.05 + 0.05 * math.sin(sec_t * 3))
                for li in range(2):
                    ang = t * 2.8 + li * math.pi
                    lx = W * 0.5 + math.cos(ang) * 340
                    ly = H * 0.55 + math.sin(ang) * 140
                    paste_sprite(bg, bank.char("prop_green_leaf"), lx, ly, 190, anchor="center", draw_shadow=False, angle_deg=t * 140)
                paste_sprite(bg, bank.char("mimi_spin_green"), W * 0.5, H * 0.80 - abs(math.sin(beat * math.pi)) * 45, 760,
                             squash_x=spin_sx, squash_y=1.0, angle_deg=tilt)
            elif cut == 1:
                # Close-up dizzy joyful spin!
                bg = bank.bg("bg_green_meadow_v", scale=1.20, pan_x=math.sin(sec_t * 2) * 0.15)
                paste_sprite(bg, bank.char("mimi_spin_green"), W * 0.5, H * 0.85, 930,
                             squash_x=spin_sx, squash_y=1.02, angle_deg=tilt * 1.2)
                paste_sprite(bg, bank.char("prop_green_leaf"), W * 0.18, H * 0.36, 220, anchor="center", draw_shadow=False, angle_deg=-t * 180)
                paste_sprite(bg, bank.char("prop_green_leaf"), W * 0.82, H * 0.36, 220, anchor="center", draw_shadow=False, angle_deg=t * 180)
            else:
                # Spin into happy surprise pose!
                bg = bank.bg("bg_green_meadow_v", scale=1.10)
                if sec_t < 6.2:
                    paste_sprite(bg, bank.char("mimi_spin_green"), W * 0.5, H * 0.80, 800, squash_x=spin_sx, angle_deg=tilt)
                else:
                    paste_sprite(bg, bank.char("mimi_surprised_excited"), W * 0.5, H * 0.82, 860, angle_deg=math.sin(t * 12) * 6)
                for li in range(3):
                    lx = W * (0.2 + 0.3 * li)
                    ly = H * 0.36 + math.cos(t * 4 + li) * 40
                    paste_sprite(bg, bank.char("prop_green_leaf"), lx, ly, 180, anchor="center", draw_shadow=False, angle_deg=t * 120)

            draw_pop_badge(bg, "GREEN!", W * 0.5, 220, f_big, (52, 186, 88))
            draw_pop_badge(bg, "SPIN! SPIN!", W * 0.5, 365, f_sub, (96, 214, 112), scale=0.95)
            draw_confetti_and_sparkles(bg, t, seed=50, count=22, palette=[(72, 213, 108), (180, 245, 130), (255, 235, 100)])

        else:
            # GRAND FINALE (Bars 18..22 -> 7.5s total)
            # Fast 0.94s medley cuts (Red -> Blue -> Yellow -> Green) + 3.75s Rainbow Celebration!
            fin_t = t - 18.0 * BAR
            if fin_t < 0.94:
                bg = bank.bg("bg_red_apples_v", scale=1.14)
                paste_sprite(bg, bank.char("mimi_stomp_red"), W * 0.5, H * 0.82, 860, squash_x=1.1, squash_y=0.92)
                draw_pop_badge(bg, "RED STOMP!", W * 0.5, 250, f_big, (238, 56, 56))
            elif fin_t < 1.88:
                bg = bank.bg("bg_blue_sky_v", scale=1.14)
                paste_sprite(bg, bank.char("mimi_jump_blue"), W * 0.5, H * 0.72, 860, squash_x=0.94, squash_y=1.1)
                draw_pop_badge(bg, "BLUE JUMP!", W * 0.5, 250, f_big, (38, 152, 245))
            elif fin_t < 2.81:
                bg = bank.bg("bg_yellow_sun_v", scale=1.14)
                paste_sprite(bg, bank.char("mimi_clap_yellow"), W * 0.5, H * 0.82, 860)
                draw_pop_badge(bg, "YELLOW CLAP!", W * 0.5, 250, f_big, (245, 184, 22))
            elif fin_t < 3.75:
                bg = bank.bg("bg_green_meadow_v", scale=1.14)
                tw = math.cos(fin_t * 9.0)
                paste_sprite(bg, bank.char("mimi_spin_green"), W * 0.5, H * 0.82, 860, squash_x=math.copysign(max(0.35, abs(tw)), tw))
                draw_pop_badge(bg, "GREEN SPIN!", W * 0.5, 250, f_big, (52, 186, 88))
            else:
                # Grand Rainbow Celebration Finale (2 cuts inside 3.75s)
                bg = bank.bg("bg_park_rainbow_v", scale=1.04 + 0.12 * ((fin_t - 3.75) / 3.75))
                bounce = abs(math.sin(beat * math.pi)) * 65
                pose = "mimi_jump_blue" if fin_t < 5.6 else "mimi_happy_wave"
                paste_sprite(bg, bank.char(pose), W * 0.5, H * 0.82 - bounce, 820, angle_deg=math.sin(beat * math.pi) * 7)
                # All 4 colorful props orbiting happily!
                props = [("prop_red_apple", 0.16, 0.42), ("prop_blue_balloon", 0.84, 0.40), ("prop_yellow_star", 0.20, 0.62), ("prop_green_leaf", 0.82, 0.62)]
                for idx, (pname, px, py) in enumerate(props):
                    paste_sprite(bg, bank.char(pname), W * px, H * py + math.sin(t * 5 + idx) * 28, 185, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 4 + idx) * 18)
                label = "DANCE WITH ME!" if fin_t < 5.6 else "YAY! GOOD JOB!"
                col = (255, 86, 120) if fin_t < 5.6 else (72, 198, 92)
                draw_pop_badge(bg, label, W * 0.5, 250, f_big, col)

            draw_confetti_and_sparkles(bg, t, seed=99, count=36)

        writer.write(bg)

    writer.close()
    print(f"[Short] DONE: {OUT_MP4}")


if __name__ == "__main__":
    build_audio()
    render_video()
