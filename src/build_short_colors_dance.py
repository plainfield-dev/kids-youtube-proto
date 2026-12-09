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
    smooth_camera,
    paste_sprite,
    draw_parallax_floating_layer,
    draw_pop_badge,
    draw_confetti_and_sparkles,
    draw_stomp_burst,
    apply_cut_transition,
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
    print("[Short] Rendering 1080x1920 vertical 24fps full-motion 5-layer parallax animation...")
    bank = AssetBank(W, H)
    writer = VideoPipeWriter(OUT_MP4, OUT_WAV, W, H, fps=FPS, crf=21)
    total_frames = int(round(TOTAL_SEC * FPS))

    f_big = bank.font(96)
    f_sub = bank.font(68)
    cam_modes = ["dolly_in", "pan_right", "dolly_out", "pan_left", "closeup_rise"]

    for fi in range(total_frames):
        t = fi / FPS
        bar = t / BAR
        beat = t / BEAT
        beat_phase = beat % 1.0
        breath = 1.0 + 0.025 * math.sin(t * 4.2)

        if bar < 2.0:
            # INTRO (0..3.75s) -> 2 cuts of 1.875s
            sub = 0 if bar < 1.0 else 1
            cut_t = t - sub * BAR
            cam = smooth_camera(t, cut_t, BAR, mode="dolly_in" if sub == 0 else "closeup_rise")
            bg = bank.bg_with_camera("bg_park_rainbow_v", cam, t)
            props = ["prop_red_apple", "prop_blue_balloon", "prop_yellow_star", "prop_green_leaf"]
            draw_parallax_floating_layer(bg, bank, cam, t, props, layer="back", seed=11)

            if sub == 0:
                bounce = abs(math.sin(beat * math.pi)) * 52
                paste_sprite(bg, bank.char("mimi_happy_wave"), W * 0.5, H * 0.78 - bounce, 710 * breath,
                             squash_x=1.0 + 0.06 * math.sin(beat * math.pi * 2),
                             squash_y=1.0 - 0.06 * math.sin(beat * math.pi * 2),
                             angle_deg=math.sin(beat * math.pi) * 7, bank=bank, cam=cam, parallax=1.42)
                draw_parallax_floating_layer(bg, bank, cam, t, props, layer="front", seed=11)
                draw_pop_badge(bg, "COLORS DANCE!", W * 0.5, 250, f_big, (255, 86, 120), t=t, cut_t=cut_t)
            else:
                paste_sprite(bg, bank.char("mimi_surprised_excited"), W * 0.5, H * 0.84, 860 * breath,
                             angle_deg=math.sin(cut_t * 8) * 6, bank=bank, cam=cam, parallax=1.45)
                draw_parallax_floating_layer(bg, bank, cam, t, props, layer="front", seed=12)
                draw_pop_badge(bg, "LET'S GO!", W * 0.5, 240, f_big, (255, 168, 38), t=t, cut_t=cut_t)
            draw_confetti_and_sparkles(bg, t, seed=10, count=24, cam=cam)
            apply_cut_transition(bg, cut_t, accent_color=(255, 235, 160))

        elif bar < 6.0:
            # RED / STOMP (3.75s..11.25s) -> 3 distinct cuts (2.5s each)
            sec_t = t - 2.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            cut_t = sec_t - cut * 2.5
            stomp_hit = math.exp(-beat_phase * 7.5)
            shake_y = stomp_hit * 22.0 * math.sin(beat_phase * 28.0)
            flip = (int(beat) % 2 == 1)
            cam = smooth_camera(t, cut_t, 2.5, mode=cam_modes[cut % len(cam_modes)], shake_y=shake_y)
            pal = [(255, 72, 72), (255, 190, 90), (255, 130, 145)]

            bg = bank.bg_with_camera("bg_red_apples_v", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_red_apple"], layer="back", seed=21, palette=pal)

            mx = W * 0.5 + (math.sin(sec_t * 2.4) * 110 if cut == 2 else 0.0)
            sz = 900 if cut == 1 else 740
            my = H * (0.85 if cut == 1 else 0.79)
            draw_stomp_burst(bg, mx, my, beat_phase, (255, 65, 65), cam=cam)
            paste_sprite(bg, bank.char("mimi_stomp_red"), mx, my - (1 - stomp_hit) * 38, sz * breath,
                         squash_x=1.0 + 0.16 * stomp_hit, squash_y=1.0 - 0.14 * stomp_hit,
                         flip_x=flip, angle_deg=(-7 if flip else 7) * stomp_hit,
                         bank=bank, cam=cam, parallax=1.45)

            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_red_apple"], layer="front", seed=21, palette=pal)
            draw_pop_badge(bg, "RED!", W * 0.5, 210, f_big, (238, 56, 56), t=t, cut_t=cut_t)
            draw_pop_badge(bg, "STOMP! STOMP!", W * 0.5, 345, f_sub, (255, 118, 66), scale=0.92 + 0.08 * stomp_hit, t=t, cut_t=cut_t)
            draw_confetti_and_sparkles(bg, t, seed=20, count=20, palette=pal, cam=cam)
            apply_cut_transition(bg, cut_t, accent_color=(255, 160, 160))

        elif bar < 10.0:
            # BLUE / JUMP (11.25s..18.75s) -> 3 distinct cuts (2.5s each)
            sec_t = t - 6.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            cut_t = sec_t - cut * 2.5
            jump_arc = abs(math.sin(beat * math.pi))
            stretch_y = 0.88 + 0.24 * jump_arc
            stretch_x = 1.12 - 0.18 * jump_arc
            cam = smooth_camera(t, cut_t, 2.5, mode=cam_modes[(cut + 1) % len(cam_modes)])
            cam.pan_y -= 0.14 * jump_arc  # Camera lifts with Mimi's jump!
            pal = [(56, 182, 255), (150, 225, 255), (255, 255, 255)]

            bg = bank.bg_with_camera("bg_blue_sky_v", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_blue_balloon"], layer="back", seed=31, palette=pal)

            sz = 870 if cut == 1 else 730
            pose = "mimi_surprised_excited" if (cut == 2 and sec_t > 6.3) else "mimi_jump_blue"
            paste_sprite(bg, bank.char(pose), W * 0.5, H * 0.82 - jump_arc * 270, sz * breath,
                         squash_x=stretch_x, squash_y=stretch_y,
                         flip_x=(cut == 1 and int(beat) % 2 == 1),
                         angle_deg=math.sin(beat * math.pi) * 9, bank=bank, cam=cam, parallax=1.45)

            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_blue_balloon"], layer="front", seed=31, palette=pal)
            draw_pop_badge(bg, "BLUE!", W * 0.5, 210, f_big, (38, 152, 245), t=t, cut_t=cut_t)
            draw_pop_badge(bg, "JUMP! JUMP!", W * 0.5, 345, f_sub, (72, 198, 255), scale=0.92 + 0.08 * jump_arc, t=t, cut_t=cut_t)
            draw_confetti_and_sparkles(bg, t, seed=30, count=22, palette=pal, cam=cam)
            apply_cut_transition(bg, cut_t, accent_color=(165, 230, 255))

        elif bar < 14.0:
            # YELLOW / CLAP (18.75s..26.25s) -> 3 distinct cuts (2.5s each)
            sec_t = t - 10.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            cut_t = sec_t - cut * 2.5
            clap_pop = math.exp(-beat_phase * 8.5)
            cam = smooth_camera(t, cut_t, 2.5, mode=cam_modes[(cut + 2) % len(cam_modes)])
            pal = [(255, 212, 59), (255, 169, 77), (255, 248, 190)]

            bg = bank.bg_with_camera("bg_yellow_sun_v", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star"], layer="back", seed=41, palette=pal)

            mx = W * 0.5 + (math.sin(beat * math.pi * 0.5) * 120 if cut == 2 else 0.0)
            sz = 900 if cut == 1 else 750
            paste_sprite(bg, bank.char("mimi_clap_yellow"), mx, H * (0.86 if cut == 1 else 0.81) - clap_pop * 32,
                         sz * (1.0 + 0.07 * clap_pop) * breath,
                         flip_x=(cut == 1 and int(beat) % 2 == 1),
                         angle_deg=math.sin(beat * math.pi) * 10, bank=bank, cam=cam, parallax=1.45)

            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star"], layer="front", seed=41, palette=pal)
            draw_pop_badge(bg, "YELLOW!", W * 0.5, 210, f_big, (245, 184, 22), t=t, cut_t=cut_t)
            draw_pop_badge(bg, "CLAP! CLAP!", W * 0.5, 345, f_sub, (255, 146, 43), scale=0.92 + 0.08 * clap_pop, t=t, cut_t=cut_t)
            draw_confetti_and_sparkles(bg, t, seed=40, count=24, palette=pal, cam=cam)
            apply_cut_transition(bg, cut_t, accent_color=(255, 242, 160))

        elif bar < 18.0:
            # GREEN / SPIN (26.25s..33.75s) -> 3 distinct cuts (2.5s each)
            sec_t = t - 14.0 * BAR
            cut = min(2, int(sec_t / 2.5))
            cut_t = sec_t - cut * 2.5
            twirl_cos = math.cos(sec_t * math.pi * 2.3)
            spin_sx = math.copysign(max(0.28, abs(twirl_cos)), twirl_cos)
            tilt = math.sin(sec_t * math.pi * 2.3) * 14.0
            cam = smooth_camera(t, cut_t, 2.5, mode=cam_modes[(cut + 3) % len(cam_modes)])
            pal = [(72, 213, 108), (170, 245, 130), (255, 235, 110)]

            bg = bank.bg_with_camera("bg_green_meadow_v", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf"], layer="back", seed=51, palette=pal)

            sz = 880 if cut == 1 else 750
            if cut == 2 and sec_t > 6.2:
                paste_sprite(bg, bank.char("mimi_surprised_excited"), W * 0.5, H * 0.82, 830 * breath,
                             angle_deg=math.sin(t * 11) * 6, bank=bank, cam=cam, parallax=1.45)
            else:
                paste_sprite(bg, bank.char("mimi_spin_green"), W * 0.5, H * 0.81 - abs(math.sin(beat * math.pi)) * 45,
                             sz * breath, squash_x=spin_sx, squash_y=1.02, angle_deg=tilt,
                             bank=bank, cam=cam, parallax=1.45)

            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf"], layer="front", seed=51, palette=pal)
            draw_pop_badge(bg, "GREEN!", W * 0.5, 210, f_big, (52, 186, 88), t=t, cut_t=cut_t)
            draw_pop_badge(bg, "SPIN! SPIN!", W * 0.5, 345, f_sub, (96, 214, 112), scale=0.95, t=t, cut_t=cut_t)
            draw_confetti_and_sparkles(bg, t, seed=50, count=24, palette=pal, cam=cam)
            apply_cut_transition(bg, cut_t, accent_color=(165, 250, 185))

        else:
            # GRAND FINALE (Bars 18..22 -> 7.5s total)
            fin_t = t - 18.0 * BAR
            all_props = ["prop_red_apple", "prop_blue_balloon", "prop_yellow_star", "prop_green_leaf"]
            if fin_t < 3.75:
                m_idx = min(3, int(fin_t / 0.9375))
                cut_t = fin_t - m_idx * 0.9375
                cam = smooth_camera(t, cut_t, 0.94, mode="dolly_in" if m_idx % 2 == 0 else "dolly_out")
                configs = [
                    ("bg_red_apples_v", "mimi_stomp_red", "RED STOMP!", (238, 56, 56), ["prop_red_apple"]),
                    ("bg_blue_sky_v", "mimi_jump_blue", "BLUE JUMP!", (38, 152, 245), ["prop_blue_balloon"]),
                    ("bg_yellow_sun_v", "mimi_clap_yellow", "YELLOW CLAP!", (245, 184, 22), ["prop_yellow_star"]),
                    ("bg_green_meadow_v", "mimi_spin_green", "GREEN SPIN!", (52, 186, 88), ["prop_green_leaf"]),
                ]
                bg_n, pose_n, lbl, col, pr = configs[m_idx]
                bg = bank.bg_with_camera(bg_n, cam, t)
                draw_parallax_floating_layer(bg, bank, cam, t, pr, layer="back", seed=60 + m_idx)
                tw = math.cos(fin_t * 9.0) if m_idx == 3 else 1.0
                sx = math.copysign(max(0.35, abs(tw)), tw) if m_idx == 3 else 1.0
                paste_sprite(bg, bank.char(pose_n), W * 0.5, H * (0.74 if m_idx == 1 else 0.82), 820 * breath,
                             squash_x=sx, bank=bank, cam=cam, parallax=1.45)
                draw_parallax_floating_layer(bg, bank, cam, t, pr, layer="front", seed=60 + m_idx)
                draw_pop_badge(bg, lbl, W * 0.5, 235, f_big, col, t=t, cut_t=cut_t)
                apply_cut_transition(bg, cut_t, trans_dur=0.16, accent_color=(255, 255, 255))
            else:
                cut_t = fin_t - 3.75
                cam = smooth_camera(t, cut_t, 3.75, mode="dolly_in")
                bg = bank.bg_with_camera("bg_park_rainbow_v", cam, t)
                draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=90)
                bounce = abs(math.sin(beat * math.pi)) * 68
                pose = "mimi_jump_blue" if fin_t < 5.6 else "mimi_happy_wave"
                paste_sprite(bg, bank.char(pose), W * 0.5, H * 0.81 - bounce, 790 * breath,
                             angle_deg=math.sin(beat * math.pi) * 8, bank=bank, cam=cam, parallax=1.45)
                draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="front", seed=90)
                label = "DANCE WITH ME!" if fin_t < 5.6 else "YAY! GOOD JOB!"
                col = (255, 86, 120) if fin_t < 5.6 else (72, 198, 92)
                draw_pop_badge(bg, label, W * 0.5, 235, f_big, col, t=t, cut_t=cut_t)
                apply_cut_transition(bg, cut_t, trans_dur=0.20, accent_color=(255, 240, 180))

            draw_confetti_and_sparkles(bg, t, seed=99, count=34, cam=cam)

        writer.write(bg)

    writer.close()
    print(f"[Short] DONE: {OUT_MP4}")


if __name__ == "__main__":
    if not os.path.exists(OUT_WAV) or os.path.getsize(OUT_WAV) < 1_000_000:
        build_audio()
    else:
        print(f"[Short] Reusing existing audio: {OUT_WAV}")
    render_video()
