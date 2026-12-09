#!/usr/bin/env python3
"""Build Video 2: 12-minute Widescreen Kids Pilot Episode (1920x1080, 24fps).
Title: "Mimi & Bobo's Rainbow Playtime!"
Structure (720s = 12:00):
  0:00 - 0:30  Cold-Open Highlight Preview (most exciting scenes first!)
  0:30 - 1:10  Dialogue 1: Mimi & Bobo Welcome Banter
  1:10 - 3:00  Corner 1: Colors Dance & Color Quiz (Mimi & Bobo Duet)
  3:00 - 3:35  Surprise Hook @ 3:00 + Dialogue 2 (Falling Stars & Balloons)
  3:35 - 5:55  Corner 2: Count 1 to 5 Playground Song (Original G-major march)
  5:55 - 6:30  Surprise Hook @ 6:00 + Dialogue 3 (Mystery Animal Sounds!)
  6:30 - 8:55  Corner 3: Happy Animal Friends Song (Puppy, Frog, Bird, Cat, Bunny)
  8:55 - 9:25  Surprise Hook @ 9:00 + Dialogue 4 (Magic Music Stage Lights Up!)
  9:25 - 11:25 Corner 4: Move Your Body Dance Song (Head, Ears, Paws, Tummy, Feet)
 11:25 - 12:00 Grand All-Friends Finale & Goodbye
"""
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from audio_engine import (
    AudioMixer,
    render_bgm_midi,
    sing_word_on_notes,
    speak_cheerful_line,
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
OUT_WAV = os.path.join(REPO_DIR, "audio", "pilot_rainbow_playtime.wav")
OUT_MP4 = os.path.join(REPO_DIR, "output", "02_rainbow_playtime_pilot_12min.mp4")

W, H = 1920, 1080
FPS = 24
TOTAL_SEC = 720.0

MIMI_VOICE = "en-US-AnaNeural"
BOBO_VOICE = "en-GB-MaisieNeural"


# ---------------------------------------------------------------------------
# Audio Builder (Original Songs + Expressive Dialogue + SFX)
# ---------------------------------------------------------------------------
def _add_song_section(
    mixer: AudioMixer,
    start_sec: float,
    bpm: float,
    chords: list,
    sing_events: list,
    style: str = "ukulele_pop",
    finale_bar: int = -1,
    bgm_gain: float = 0.45,
):
    beat = 60.0 / bpm
    melody_midi = []
    for bar, b_in, _txt, notes, dur_b, _voice, _harm in sing_events:
        abs_b = bar * 4.0 + b_in
        step = dur_b / max(1, len(notes))
        for ni, mn in enumerate(notes):
            melody_midi.append((abs_b + ni * step, step, mn - 12, 58))

    bgm = render_bgm_midi(bpm, chords, melody_notes=melody_midi, finale_start_bar=finale_bar, style=style)
    mixer.add_stereo(bgm, start_sec, gain=bgm_gain)

    for bar, b_in, txt, notes, dur_b, voice, harm in sing_events:
        t_pos = start_sec + (bar * 4.0 + b_in) * beat
        wav = sing_word_on_notes(
            txt, notes, target_dur=dur_b * beat, voice=voice, double_track=True, harmony_semitones=harm
        )
        pan = -0.15 if voice == MIMI_VOICE else 0.15
        mixer.add_mono(wav, t_pos, gain=0.92, pan=pan)


def _add_dialogue_section(mixer: AudioMixer, start_sec: float, dur_sec: float, lines: list, chords: list):
    """lines: list of (offset_sec, speaker, text, sfx_name_or_None)"""
    # Gentle cheerful underscore BGM
    bgm = render_bgm_midi(116.0, chords, melody_notes=None, finale_start_bar=-1, style="ukulele_pop")
    max_s = int(dur_sec * 44100)
    if len(bgm) > max_s:
        bgm = bgm[:max_s]
    # Fade out last 1s
    fade = min(44100, len(bgm) // 4)
    bgm[-fade:, 0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    bgm[-fade:, 1] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    mixer.add_stereo(bgm, start_sec, gain=0.25)

    sfx_map = {
        "sparkle": sfx_sparkle(),
        "pop": sfx_pop(),
        "fanfare": sfx_fanfare(),
        "jump": sfx_jump(),
        "clap": sfx_clap(),
        "stomp": sfx_stomp(),
        "spin": sfx_spin(),
    }

    for off, spk, txt, sfx_k in lines:
        voice = MIMI_VOICE if spk == "mimi" else BOBO_VOICE
        shift = 0.6 if spk == "mimi" else 1.4
        pan = -0.25 if spk == "mimi" else 0.25
        wav = speak_cheerful_line(txt, voice=voice, pitch_shift_semi=shift, rate="+6%")
        mixer.add_mono(wav, start_sec + off, gain=0.92, pan=pan)
        if sfx_k and sfx_k in sfx_map:
            mixer.add_mono(sfx_map[sfx_k], start_sec + off + 0.05, gain=0.58)


def build_audio():
    print("[Pilot] Building 12-minute full audio soundtrack...")
    mixer = AudioMixer(TOTAL_SEC + 1.0)
    stomp_s, jump_s, clap_s, spin_s = sfx_stomp(), sfx_jump(), sfx_clap(), sfx_spin()
    sparkle_s, pop_s, fanfare_s = sfx_sparkle(), sfx_pop(), sfx_fanfare()

    # =========================================================================
    # 0:00 - 0:30  COLD-OPEN HIGHLIGHT PREVIEW (16 bars @ 128 BPM = 30.0s)
    # =========================================================================
    co_chords = ["C", "G", "Am", "F", "C", "F", "G", "C", "D", "G", "A", "D", "D", "G", "A", "D"]
    co_sing = [
        (0, 0.5, "Rain-bow", [76, 79], 1.5, MIMI_VOICE, 4),
        (0, 2.2, "Play-time!", [84, 79], 1.5, BOBO_VOICE, 4),
        (2, 0.0, "Red stomp!", [79, 76], 1.6, MIMI_VOICE, 0),
        (2, 2.0, "Blue jump!", [81, 84], 1.6, BOBO_VOICE, 4),
        (4, 0.0, "One, two,", [76, 79], 1.5, MIMI_VOICE, 0),
        (4, 2.0, "three, four, five!", [81, 83, 84], 1.8, BOBO_VOICE, 4),
        (6, 0.0, "Woof! Ribbit!", [79, 81], 1.6, MIMI_VOICE, 0),
        (6, 2.0, "Tweet! Yay!", [84, 86], 1.6, BOBO_VOICE, 4),
        (8, 0.0, "Head!", [81], 0.9, MIMI_VOICE, 0),
        (8, 1.0, "Paws!", [83], 0.9, BOBO_VOICE, 0),
        (8, 2.0, "Dance!", [86], 1.6, MIMI_VOICE, 4),
        (10, 0.0, "Sing", [81], 0.9, MIMI_VOICE, 4),
        (10, 1.0, "and", [83], 0.8, BOBO_VOICE, 0),
        (10, 2.0, "play!", [86], 1.6, MIMI_VOICE, 4),
        (12, 0.0, "Come", [81], 0.9, BOBO_VOICE, 0),
        (12, 1.0, "on!", [83], 0.9, MIMI_VOICE, 4),
        (12, 2.0, "Let's go!", [86, 88], 1.6, MIMI_VOICE, 4),
        (14, 0.5, "Yay!", [86], 1.4, MIMI_VOICE, 4),
        (14, 2.2, "Hooray!", [88, 86], 1.5, BOBO_VOICE, 4),
    ]
    _add_song_section(mixer, 0.0, 128.0, co_chords, co_sing, finale_bar=8, bgm_gain=0.46)
    mixer.add_mono(fanfare_s, 0.1, gain=0.60)
    mixer.add_mono(stomp_s, 3.75, gain=0.75)
    mixer.add_mono(jump_s, 5.2, gain=0.72)
    mixer.add_mono(pop_s, 7.6, gain=0.68)
    mixer.add_mono(sparkle_s, 14.8, gain=0.58)
    mixer.add_mono(fanfare_s, 26.5, gain=0.62)

    # =========================================================================
    # 0:30 - 1:10  DIALOGUE 1: WELCOME BANTER (40s)
    # =========================================================================
    d1_lines = [
        (1.0,  "mimi", "Hi friends! I am Mimi!", "sparkle"),
        (5.5,  "bobo", "And I am Bobo! Hello!", "jump"),
        (10.0, "mimi", "Look at the big rainbow today!", "sparkle"),
        (15.0, "bobo", "Wow! So many bright colors!", "pop"),
        (20.0, "mimi", "Red, blue, yellow, and green!", None),
        (25.0, "bobo", "Let's dance with colors together!", "clap"),
        (30.5, "mimi", "Stand up! Ready, set, go!", "fanfare"),
    ]
    _add_dialogue_section(mixer, 30.0, 40.0, d1_lines, ["C", "G", "Am", "F"] * 5)

    # =========================================================================
    # 1:10 - 3:00  CORNER 1: COLORS DANCE & QUIZ (110s -> 56 bars @ 122.18 BPM)
    # =========================================================================
    c1_bpm = 122.18
    c1_beat = 60.0 / c1_bpm
    c1_chords = (
        # Intro 4
        ["C", "F", "G", "C"]
        # Red Stomp 8
        + ["C", "F", "G", "C", "C", "F", "G", "C"]
        # Blue Jump 8
        + ["C", "G", "Am", "F", "C", "G", "Am", "F"]
        # Yellow Clap 8
        + ["F", "C", "G", "C", "F", "C", "G", "C"]
        # Green Spin 8
        + ["Am", "F", "G", "C", "Am", "F", "G", "C"]
        # Color Quiz Interactive Bridge 8
        + ["C", "G", "F", "C", "C", "G", "F", "G"]
        # Duet Grand Finale (key-up to D major!) 12
        + ["D", "G", "A", "D", "D", "G", "A", "D", "D", "G", "A", "D"]
    )
    c1_sing = [
        # Intro
        (0, 0.5, "Colors!", [72, 76], 1.5, MIMI_VOICE, 0),
        (1, 0.5, "Dance!", [79], 1.5, BOBO_VOICE, 4),
        (2, 0.5, "Mimi", [76, 79], 1.3, MIMI_VOICE, 0),
        (2, 2.2, "and Bobo!", [81, 79], 1.5, BOBO_VOICE, 4),
        (3, 1.0, "Let's go!", [84], 2.0, MIMI_VOICE, 4),

        # RED (Bars 4-11)
        (4, 0.0, "Red!", [79], 0.9, MIMI_VOICE, 0),
        (4, 1.0, "Red!", [76], 0.9, BOBO_VOICE, 0),
        (4, 2.0, "Stomp!", [72], 0.9, MIMI_VOICE, 0),
        (4, 3.0, "Stomp!", [72], 0.9, BOBO_VOICE, 0),
        (5, 0.0, "Big", [76], 0.8, MIMI_VOICE, 0),
        (5, 1.0, "red", [79], 0.8, MIMI_VOICE, 0),
        (5, 2.0, "apples!", [81, 79], 1.6, BOBO_VOICE, 4),
        (6, 0.0, "Stomp,", [79], 0.9, MIMI_VOICE, 0),
        (6, 1.0, "stomp,", [76], 0.9, BOBO_VOICE, 0),
        (6, 2.0, "stomp!", [74, 72], 1.6, MIMI_VOICE, 4),
        (7, 0.0, "Boom,", [72], 0.9, BOBO_VOICE, 0),
        (7, 1.0, "boom!", [76], 0.9, MIMI_VOICE, 0),
        (7, 2.0, "Red!", [79], 1.6, MIMI_VOICE, 4),
        (8, 0.0, "Lift", [76], 0.8, MIMI_VOICE, 0),
        (8, 1.0, "your", [79], 0.8, MIMI_VOICE, 0),
        (8, 2.0, "feet!", [81], 1.5, BOBO_VOICE, 4),
        (9, 0.0, "Stomp", [79], 0.9, MIMI_VOICE, 0),
        (9, 1.0, "to the", [76, 74], 0.9, MIMI_VOICE, 0),
        (9, 2.0, "beat!", [72], 1.6, BOBO_VOICE, 4),
        (10, 0.0, "Red,", [76], 0.9, MIMI_VOICE, 0),
        (10, 1.0, "red,", [79], 0.9, BOBO_VOICE, 0),
        (10, 2.0, "stomp!", [84], 1.6, MIMI_VOICE, 4),
        (11, 0.5, "Yay!", [84], 2.0, BOBO_VOICE, 4),

        # BLUE (Bars 12-19)
        (12, 0.0, "Blue!", [79], 0.9, BOBO_VOICE, 0),
        (12, 1.0, "Blue!", [81], 0.9, MIMI_VOICE, 0),
        (12, 2.0, "Jump!", [84], 0.9, BOBO_VOICE, 4),
        (12, 3.0, "High!", [84], 0.9, MIMI_VOICE, 4),
        (13, 0.0, "Up", [81], 0.8, MIMI_VOICE, 0),
        (13, 1.0, "to the", [79, 76], 0.9, MIMI_VOICE, 0),
        (13, 2.0, "sky!", [84], 1.6, BOBO_VOICE, 4),
        (14, 0.0, "Jump,", [84], 0.9, BOBO_VOICE, 0),
        (14, 1.0, "jump,", [81], 0.9, MIMI_VOICE, 0),
        (14, 2.0, "jump!", [79], 1.6, BOBO_VOICE, 4),
        (15, 0.0, "Boing!", [79], 0.9, MIMI_VOICE, 0),
        (15, 1.0, "Boing!", [81], 0.9, BOBO_VOICE, 0),
        (15, 2.0, "Blue!", [84], 1.6, MIMI_VOICE, 4),
        (16, 0.0, "Blue", [79], 0.9, BOBO_VOICE, 0),
        (16, 1.0, "bal-loons", [81, 84], 1.3, BOBO_VOICE, 0),
        (16, 2.5, "float!", [84], 1.2, MIMI_VOICE, 4),
        (17, 0.0, "Jump", [81], 0.9, MIMI_VOICE, 0),
        (17, 1.0, "so", [79], 0.8, BOBO_VOICE, 0),
        (17, 2.0, "high!", [84], 1.6, MIMI_VOICE, 4),
        (18, 0.0, "Blue,", [79], 0.9, MIMI_VOICE, 0),
        (18, 1.0, "blue,", [81], 0.9, BOBO_VOICE, 0),
        (18, 2.0, "jump!", [84], 1.6, MIMI_VOICE, 4),
        (19, 0.5, "Whee!", [86], 2.0, BOBO_VOICE, 4),

        # YELLOW (Bars 20-27)
        (20, 0.0, "Yel-low!", [81, 79], 1.5, MIMI_VOICE, 0),
        (20, 2.0, "Clap!", [76], 0.9, BOBO_VOICE, 0),
        (20, 3.0, "Clap!", [76], 0.9, MIMI_VOICE, 0),
        (21, 0.0, "Sun-ny", [77, 79], 1.4, MIMI_VOICE, 0),
        (21, 1.8, "bright!", [81], 1.6, BOBO_VOICE, 4),
        (22, 0.0, "Clap,", [79], 0.9, MIMI_VOICE, 0),
        (22, 1.0, "clap,", [81], 0.9, BOBO_VOICE, 0),
        (22, 2.0, "clap!", [79], 1.6, MIMI_VOICE, 4),
        (23, 0.0, "Hap-py", [72, 76], 1.4, BOBO_VOICE, 0),
        (23, 1.8, "stars!", [79], 1.6, MIMI_VOICE, 4),
        (24, 0.0, "Clap", [81], 0.9, MIMI_VOICE, 0),
        (24, 1.0, "your", [79], 0.8, MIMI_VOICE, 0),
        (24, 2.0, "paws!", [84], 1.6, BOBO_VOICE, 4),
        (25, 0.0, "Shine", [79], 0.9, BOBO_VOICE, 0),
        (25, 1.0, "so", [81], 0.8, MIMI_VOICE, 0),
        (25, 2.0, "bright!", [84], 1.6, MIMI_VOICE, 4),
        (26, 0.0, "Yel-low,", [81, 79], 1.5, MIMI_VOICE, 0),
        (26, 2.0, "clap!", [84], 1.6, BOBO_VOICE, 4),
        (27, 0.5, "Yay!", [84], 2.0, MIMI_VOICE, 4),

        # GREEN (Bars 28-35)
        (28, 0.0, "Green!", [81], 0.9, BOBO_VOICE, 0),
        (28, 1.0, "Green!", [79], 0.9, MIMI_VOICE, 0),
        (28, 2.0, "Spin!", [76], 0.9, BOBO_VOICE, 0),
        (28, 3.0, "Round!", [79], 0.9, MIMI_VOICE, 4),
        (29, 0.0, "Twirl", [81], 0.9, MIMI_VOICE, 0),
        (29, 1.0, "a-round!", [84, 83], 1.6, BOBO_VOICE, 4),
        (30, 0.0, "Spin,", [79], 0.9, MIMI_VOICE, 0),
        (30, 1.0, "spin,", [76], 0.9, BOBO_VOICE, 0),
        (30, 2.0, "spin!", [79], 1.6, MIMI_VOICE, 4),
        (31, 0.0, "Whoosh!", [84], 1.3, BOBO_VOICE, 4),
        (31, 1.6, "So fun!", [81, 79], 1.6, MIMI_VOICE, 4),
        (32, 0.0, "Green", [81], 0.9, MIMI_VOICE, 0),
        (32, 1.0, "leaves", [79], 0.9, MIMI_VOICE, 0),
        (32, 2.0, "dance!", [84], 1.6, BOBO_VOICE, 4),
        (33, 0.0, "Spin", [81], 0.9, BOBO_VOICE, 0),
        (33, 1.0, "with", [79], 0.8, MIMI_VOICE, 0),
        (33, 2.0, "me!", [84], 1.6, MIMI_VOICE, 4),
        (34, 0.0, "Green,", [79], 0.9, MIMI_VOICE, 0),
        (34, 1.0, "green,", [81], 0.9, BOBO_VOICE, 0),
        (34, 2.0, "spin!", [84], 1.6, MIMI_VOICE, 4),
        (35, 0.5, "Whee!", [84], 2.0, MIMI_VOICE, 4),

        # COLOR QUIZ BRIDGE (Bars 36-43)
        (36, 0.0, "What", [76], 0.8, MIMI_VOICE, 0),
        (36, 0.9, "co-lor?", [79, 76], 1.4, MIMI_VOICE, 0),
        (37, 0.5, "RED!", [84], 1.8, BOBO_VOICE, 4),
        (38, 0.0, "What", [76], 0.8, BOBO_VOICE, 0),
        (38, 0.9, "co-lor?", [79, 76], 1.4, BOBO_VOICE, 0),
        (39, 0.5, "BLUE!", [84], 1.8, MIMI_VOICE, 4),
        (40, 0.0, "What", [76], 0.8, MIMI_VOICE, 0),
        (40, 0.9, "co-lor?", [79, 76], 1.4, MIMI_VOICE, 0),
        (41, 0.5, "YEL-LOW!", [84, 81], 1.8, BOBO_VOICE, 4),
        (42, 0.0, "What", [76], 0.8, BOBO_VOICE, 0),
        (42, 0.9, "co-lor?", [79, 76], 1.4, BOBO_VOICE, 0),
        (43, 0.5, "GREEN!", [86], 1.8, MIMI_VOICE, 4),

        # DUET FINALE D MAJOR (Bars 44-55)
        (44, 0.0, "Red stomp!", [81, 78], 1.7, MIMI_VOICE, 4),
        (44, 2.0, "Blue jump!", [83, 86], 1.7, BOBO_VOICE, 4),
        (45, 0.0, "Yel-low clap!", [81, 83, 86], 1.8, MIMI_VOICE, 4),
        (45, 2.0, "Green spin!", [88, 86], 1.7, BOBO_VOICE, 4),
        (46, 0.0, "Rain-bow", [86, 85], 1.6, MIMI_VOICE, 4),
        (46, 2.0, "dance!", [83], 1.6, BOBO_VOICE, 4),
        (47, 0.5, "Yay!", [86], 2.0, MIMI_VOICE, 4),
        (48, 0.0, "Red stomp!", [81, 78], 1.7, BOBO_VOICE, 4),
        (48, 2.0, "Blue jump!", [83, 86], 1.7, MIMI_VOICE, 4),
        (49, 0.0, "Yel-low clap!", [81, 83, 86], 1.8, BOBO_VOICE, 4),
        (49, 2.0, "Green spin!", [88, 86], 1.7, MIMI_VOICE, 4),
        (50, 0.0, "Dance", [86], 0.9, MIMI_VOICE, 4),
        (50, 1.0, "to-ge-ther!", [85, 83, 81], 2.0, BOBO_VOICE, 4),
        (51, 0.5, "Hoo-ray!", [86, 88], 2.2, MIMI_VOICE, 4),
        (52, 0.5, "Good", [81], 1.0, MIMI_VOICE, 4),
        (52, 1.8, "job!", [86], 1.8, BOBO_VOICE, 4),
        (54, 0.5, "Yay!", [86], 2.5, MIMI_VOICE, 4),
    ]
    _add_song_section(mixer, 70.0, c1_bpm, c1_chords, c1_sing, finale_bar=44, bgm_gain=0.45)
    # Sync key SFX in Corner 1
    for b in [18, 19, 24, 25, 26, 36, 40]:
        mixer.add_mono(stomp_s, 70.0 + b * c1_beat, gain=0.72)
    for b in [50, 51, 56, 57, 68, 74]:
        mixer.add_mono(jump_s, 70.0 + b * c1_beat, gain=0.68)
    for b in [82, 83, 88, 89, 96, 106]:
        mixer.add_mono(clap_s, 70.0 + b * c1_beat, gain=0.78)
    for b in [114, 117, 120, 128, 138]:
        mixer.add_mono(spin_s, 70.0 + b * c1_beat, gain=0.68)
    mixer.add_mono(fanfare_s, 70.0 + 44 * 4 * c1_beat, gain=0.58)

    # =========================================================================
    # 3:00 - 3:35  SURPRISE HOOK @ 3:00 + DIALOGUE 2 (35s)
    # =========================================================================
    d2_lines = [
        (0.8,  "mimi", "Whoa! Bobo, look up in the sky!", "sparkle"),
        (5.5,  "bobo", "Shiny stars and balloons are falling!", "pop"),
        (11.0, "mimi", "Ooh! How many are there?", "pop"),
        (16.0, "bobo", "Let's count them together!", "sparkle"),
        (21.5, "mimi", "One, two, three, four, five!", "clap"),
        (27.5, "bobo", "Yay! Time for our Counting Song!", "fanfare"),
    ]
    _add_dialogue_section(mixer, 180.0, 35.0, d2_lines, ["G", "C", "D", "G"] * 4 + ["G", "D"])

    # =========================================================================
    # 3:35 - 5:55  CORNER 2: COUNT 1 TO 5 SONG (140s -> 70 bars @ 120 BPM)
    # =========================================================================
    c2_bpm = 120.0  # 1 bar = 2.0s exactly! 70 bars = 140s!
    c2_chords = (
        ["G", "C", "D", "G"] * 4   # 0..15: Intro + Count Apples 1-5
        + ["G", "Em", "C", "D"] * 4  # 16..31: Count Balloons 1-5
        + ["C", "G", "D", "G"] * 4   # 32..47: Count Stars 1-5
        + ["G", "C", "D", "G"] * 3   # 48..59: Jump & Count 1-5 Interactive
        + ["A", "D", "E", "A"]       # fallback -> use D, G, A, D for key-up finale!
    )
    # Fix finale chords to supported keys (D, G, A, Bm)
    c2_chords = (
        ["G", "C", "D", "G"] * 4
        + ["G", "Em", "C", "D"] * 4
        + ["C", "G", "D", "G"] * 4
        + ["G", "C", "D", "G"] * 3
        + ["D", "G", "A", "D"] * 2 + ["D", "A"]
    )  # 16+16+16+12+10 = 70 bars = 140.0s!
    c2_sing = [
        # Intro (0-3)
        (0, 0.5, "Count", [79], 1.2, MIMI_VOICE, 0),
        (0, 2.0, "with me!", [83, 86], 1.6, BOBO_VOICE, 4),
        (1, 0.5, "One", [79], 0.8, MIMI_VOICE, 0),
        (1, 1.5, "to", [81], 0.7, MIMI_VOICE, 0),
        (1, 2.4, "five!", [83], 1.4, BOBO_VOICE, 4),
        (2, 0.5, "Count", [81], 1.0, MIMI_VOICE, 0),
        (2, 2.0, "to-ge-ther!", [83, 81, 79], 1.8, BOBO_VOICE, 4),
        (3, 1.0, "Let's go!", [86], 2.0, MIMI_VOICE, 4),

        # Verse 1: Apples 1 to 5 (Bars 4-15)
        (4, 0.0, "One!", [79], 1.5, MIMI_VOICE, 0),
        (4, 2.0, "One red ap-ple!", [79, 81, 83, 79], 1.8, BOBO_VOICE, 0),
        (6, 0.0, "Two!", [81], 1.5, MIMI_VOICE, 0),
        (6, 2.0, "Two red ap-ples!", [81, 83, 84, 81], 1.8, BOBO_VOICE, 0),
        (8, 0.0, "Three!", [83], 1.5, MIMI_VOICE, 0),
        (8, 2.0, "Three red ap-ples!", [83, 84, 86, 83], 1.8, BOBO_VOICE, 4),
        (10, 0.0, "Four!", [84], 1.5, MIMI_VOICE, 0),
        (10, 2.0, "Four red ap-ples!", [84, 83, 81, 79], 1.8, BOBO_VOICE, 4),
        (12, 0.0, "Five!", [86], 1.5, MIMI_VOICE, 4),
        (12, 2.0, "Five red ap-ples!", [86, 84, 83, 79], 1.8, MIMI_VOICE, 4),
        (14, 0.0, "One, two, three,", [79, 81, 83], 1.8, MIMI_VOICE, 0),
        (14, 2.0, "four, five!", [84, 86], 1.6, BOBO_VOICE, 4),
        (15, 0.5, "Yum-my!", [86, 83], 2.0, MIMI_VOICE, 4),

        # Verse 2: Blue Balloons 1 to 5 (Bars 16-31)
        (16, 0.5, "Look!", [79], 1.2, BOBO_VOICE, 0),
        (16, 2.0, "Blue bal-loons!", [83, 86, 83], 1.8, BOBO_VOICE, 4),
        (18, 0.0, "One!", [79], 1.5, BOBO_VOICE, 0),
        (18, 2.0, "Pop! Pop!", [83, 86], 1.6, MIMI_VOICE, 0),
        (20, 0.0, "Two!", [81], 1.5, BOBO_VOICE, 0),
        (20, 2.0, "Up they float!", [81, 83, 86], 1.8, MIMI_VOICE, 0),
        (22, 0.0, "Three!", [83], 1.5, BOBO_VOICE, 0),
        (22, 2.0, "High in the sky!", [83, 84, 86], 1.8, MIMI_VOICE, 4),
        (24, 0.0, "Four!", [84], 1.5, BOBO_VOICE, 0),
        (24, 2.0, "Blue bal-loons!", [84, 83, 81], 1.8, MIMI_VOICE, 4),
        (26, 0.0, "Five!", [86], 1.5, BOBO_VOICE, 4),
        (26, 2.0, "Five bal-loons!", [86, 84, 83], 1.8, MIMI_VOICE, 4),
        (28, 0.0, "One, two,", [79, 81], 1.5, MIMI_VOICE, 0),
        (28, 2.0, "three, four, five!", [83, 84, 86], 1.8, BOBO_VOICE, 4),
        (30, 0.5, "Whee!", [86], 2.0, BOBO_VOICE, 4),

        # Verse 3: Golden Stars 1 to 5 (Bars 32-47)
        (32, 0.5, "Twink-le", [84, 83], 1.4, MIMI_VOICE, 0),
        (32, 2.2, "stars!", [86], 1.6, BOBO_VOICE, 4),
        (34, 0.0, "One star!", [79, 83], 1.6, MIMI_VOICE, 0),
        (36, 0.0, "Two stars!", [81, 84], 1.6, BOBO_VOICE, 0),
        (38, 0.0, "Three stars!", [83, 86], 1.6, MIMI_VOICE, 4),
        (40, 0.0, "Four stars!", [84, 86], 1.6, BOBO_VOICE, 4),
        (42, 0.0, "Five stars!", [86, 88], 1.8, MIMI_VOICE, 4),
        (44, 0.0, "Shine", [84], 0.9, MIMI_VOICE, 0),
        (44, 1.0, "so", [83], 0.9, BOBO_VOICE, 0),
        (44, 2.0, "bright!", [86], 1.8, MIMI_VOICE, 4),
        (46, 0.5, "One, two, three, four, five!", [79, 81, 83, 84, 86], 2.8, BOBO_VOICE, 4),

        # Interactive Jump & Count (Bars 48-59)
        (48, 0.5, "Let's jump", [79, 83], 1.5, MIMI_VOICE, 0),
        (48, 2.2, "five times!", [86, 83], 1.6, BOBO_VOICE, 4),
        (50, 0.0, "Jump! One!", [79, 83], 1.6, MIMI_VOICE, 0),
        (51, 0.0, "Jump! Two!", [81, 84], 1.6, BOBO_VOICE, 0),
        (52, 0.0, "Jump! Three!", [83, 86], 1.6, MIMI_VOICE, 0),
        (53, 0.0, "Jump! Four!", [84, 86], 1.6, BOBO_VOICE, 4),
        (54, 0.0, "Jump! Five!", [86, 88], 1.8, MIMI_VOICE, 4),
        (56, 0.0, "Clap! One, two,", [79, 81, 83], 1.8, BOBO_VOICE, 0),
        (57, 0.0, "three, four, five!", [84, 86], 1.8, MIMI_VOICE, 4),
        (58, 0.5, "Su-per!", [86, 83], 2.0, BOBO_VOICE, 4),

        # Counting Finale Key-Up D Major (Bars 60-69)
        (60, 0.0, "One!", [81], 0.9, MIMI_VOICE, 4),
        (60, 1.0, "Two!", [83], 0.9, BOBO_VOICE, 4),
        (60, 2.0, "Three!", [85], 0.9, MIMI_VOICE, 4),
        (60, 3.0, "Four!", [86], 0.9, BOBO_VOICE, 4),
        (61, 0.5, "FIVE!", [88], 2.2, MIMI_VOICE, 4),
        (63, 0.0, "Count", [81], 0.9, MIMI_VOICE, 4),
        (63, 1.0, "with", [83], 0.9, BOBO_VOICE, 0),
        (63, 2.0, "us!", [86], 1.8, MIMI_VOICE, 4),
        (65, 0.0, "One, two, three,", [81, 83, 85], 1.8, BOBO_VOICE, 4),
        (66, 0.0, "four, five!", [86, 88], 1.8, MIMI_VOICE, 4),
        (68, 0.5, "Good job!", [86, 88], 2.2, MIMI_VOICE, 4),
    ]
    _add_song_section(mixer, 215.0, c2_bpm, c2_chords, c2_sing, style="march", finale_bar=60, bgm_gain=0.44)
    for bar_pop in [4, 6, 8, 10, 12, 18, 20, 22, 24, 26, 34, 36, 38, 40, 42]:
        mixer.add_mono(pop_s, 215.0 + bar_pop * 2.0, gain=0.68)
    for bar_j in [50, 51, 52, 53, 54]:
        mixer.add_mono(jump_s, 215.0 + bar_j * 2.0, gain=0.70)
    mixer.add_mono(fanfare_s, 215.0 + 60 * 2.0, gain=0.58)

    # =========================================================================
    # 5:55 - 6:30  SURPRISE HOOK @ 6:00 + DIALOGUE 3 (35s)
    # =========================================================================
    d3_lines = [
        (0.8,  "mimi", "Wait! Listen! Who is that?", "sparkle"),
        (5.5,  "bobo", "Woof woof! Ribbit ribbit! Tweet tweet!", "pop"),
        (11.5, "mimi", "Ooh! Our animal friends are at the farm!", "sparkle"),
        (17.5, "bobo", "A puppy, a green frog, and a blue bird!", "jump"),
        (23.5, "mimi", "Let's go say hello and sing!", "clap"),
        (28.5, "bobo", "Yeah! Animal Friends Song!", "fanfare"),
    ]
    _add_dialogue_section(mixer, 355.0, 35.0, d3_lines, ["F", "C", "Dm", "Bb"] * 4 + ["F", "C"])

    # =========================================================================
    # 6:30 - 8:55  CORNER 3: HAPPY ANIMAL FRIENDS SONG (145s -> 75 bars @ 124.14 BPM)
    # =========================================================================
    c3_bpm = 124.14
    c3_beat = 60.0 / c3_bpm
    c3_chords = (
        ["F", "Bb", "C", "F"] * 4    # 0..15: Intro + Puppy (Woof!)
        + ["F", "Dm", "Bb", "C"] * 4  # 16..31: Frog (Ribbit Hop!)
        + ["Bb", "F", "C", "F"] * 4   # 32..47: Bird (Tweet Fly!)
        + ["F", "Bb", "C", "F"] * 4   # 48..63: Cat (Meow!) & Bunny (Hop!)
        + ["G", "C", "D", "G"] * 2 + ["G", "C", "D"]  # 64..74: Key-up G Major All-Animal Chorus!
    )  # 75 bars = 145.0s
    c3_sing = [
        # Intro (0-3)
        (0, 0.5, "An-i-mal", [77, 81, 84], 1.8, MIMI_VOICE, 0),
        (1, 0.5, "friends!", [84], 1.8, BOBO_VOICE, 4),
        (2, 0.5, "Say hel-lo!", [81, 84, 86], 2.0, MIMI_VOICE, 4),

        # Puppy (4-15)
        (4, 0.0, "Here", [77], 0.8, MIMI_VOICE, 0),
        (4, 1.0, "comes", [81], 0.8, MIMI_VOICE, 0),
        (4, 2.0, "Pup-py!", [84, 81], 1.6, MIMI_VOICE, 4),
        (6, 0.0, "Woof!", [81], 0.9, BOBO_VOICE, 0),
        (6, 1.0, "Woof!", [84], 0.9, BOBO_VOICE, 0),
        (6, 2.0, "Woof!", [81], 1.4, MIMI_VOICE, 4),
        (8, 0.0, "Wag", [77], 0.9, MIMI_VOICE, 0),
        (8, 1.0, "your", [81], 0.8, MIMI_VOICE, 0),
        (8, 2.0, "tail!", [84], 1.6, BOBO_VOICE, 4),
        (10, 0.0, "Woof, woof,", [84, 81], 1.5, BOBO_VOICE, 0),
        (10, 2.0, "pup-py!", [79, 77], 1.6, MIMI_VOICE, 4),
        (12, 0.0, "Run", [81], 0.9, MIMI_VOICE, 0),
        (12, 1.0, "and", [84], 0.8, BOBO_VOICE, 0),
        (12, 2.0, "play!", [86], 1.6, MIMI_VOICE, 4),
        (14, 0.5, "Woof! Yay!", [84, 86], 2.0, BOBO_VOICE, 4),

        # Frog (16-31)
        (16, 0.0, "Look!", [77], 0.9, BOBO_VOICE, 0),
        (16, 1.2, "Green Frog!", [81, 84], 1.8, BOBO_VOICE, 4),
        (18, 0.0, "Rib-bit!", [81, 84], 1.4, MIMI_VOICE, 0),
        (18, 2.0, "Rib-bit!", [84, 86], 1.4, BOBO_VOICE, 4),
        (20, 0.0, "Hop,", [84], 0.9, MIMI_VOICE, 0),
        (20, 1.0, "hop,", [81], 0.9, BOBO_VOICE, 0),
        (20, 2.0, "hop!", [86], 1.6, MIMI_VOICE, 4),
        (22, 0.0, "Jump", [81], 0.9, BOBO_VOICE, 0),
        (22, 1.0, "by the", [84, 81], 0.9, BOBO_VOICE, 0),
        (22, 2.0, "pond!", [77], 1.6, MIMI_VOICE, 4),
        (24, 0.0, "Rib-bit!", [81, 84], 1.4, BOBO_VOICE, 0),
        (24, 2.0, "Hop high!", [86, 84], 1.6, MIMI_VOICE, 4),
        (26, 0.0, "Boing!", [84], 1.0, MIMI_VOICE, 0),
        (26, 1.5, "Boing!", [86], 1.4, BOBO_VOICE, 4),
        (28, 0.0, "Green", [81], 0.9, MIMI_VOICE, 0),
        (28, 1.0, "frog", [84], 0.9, BOBO_VOICE, 0),
        (28, 2.0, "hops!", [86], 1.6, MIMI_VOICE, 4),
        (30, 0.5, "Rib-bit! Yay!", [84, 86], 2.0, BOBO_VOICE, 4),

        # Bird (32-47)
        (32, 0.0, "Look up!", [81, 84], 1.6, MIMI_VOICE, 0),
        (32, 2.0, "Blue Bird!", [86, 84], 1.6, BOBO_VOICE, 4),
        (34, 0.0, "Tweet!", [86], 0.9, MIMI_VOICE, 0),
        (34, 1.0, "Tweet!", [88], 0.9, BOBO_VOICE, 0),
        (34, 2.0, "Tweet!", [86], 1.4, MIMI_VOICE, 4),
        (36, 0.0, "Flap", [81], 0.9, BOBO_VOICE, 0),
        (36, 1.0, "your", [84], 0.8, BOBO_VOICE, 0),
        (36, 2.0, "wings!", [86], 1.6, MIMI_VOICE, 4),
        (38, 0.0, "Fly", [84], 0.9, MIMI_VOICE, 0),
        (38, 1.0, "so", [86], 0.8, MIMI_VOICE, 0),
        (38, 2.0, "high!", [88], 1.6, BOBO_VOICE, 4),
        (40, 0.0, "Tweet, tweet,", [86, 88], 1.5, MIMI_VOICE, 0),
        (40, 2.0, "sing!", [84], 1.6, BOBO_VOICE, 4),
        (42, 0.0, "In the", [81, 84], 1.2, BOBO_VOICE, 0),
        (42, 1.5, "sky!", [86], 1.8, MIMI_VOICE, 4),
        (44, 0.0, "Flap, flap,", [84, 81], 1.5, MIMI_VOICE, 0),
        (44, 2.0, "fly!", [86], 1.6, BOBO_VOICE, 4),
        (46, 0.5, "Tweet! Yay!", [86, 88], 2.0, MIMI_VOICE, 4),

        # Cat & Bunny (48-63)
        (48, 0.0, "Kit-ty", [77, 81], 1.4, MIMI_VOICE, 0),
        (48, 1.8, "says Meow!", [84, 86], 1.8, MIMI_VOICE, 4),
        (50, 0.0, "Meow!", [84], 1.2, MIMI_VOICE, 0),
        (50, 1.8, "Meow!", [86], 1.5, MIMI_VOICE, 4),
        (52, 0.0, "Bun-ny", [81, 84], 1.4, BOBO_VOICE, 0),
        (52, 1.8, "loves to hop!", [86, 84, 81], 1.8, BOBO_VOICE, 4),
        (54, 0.0, "Hop!", [84], 1.0, BOBO_VOICE, 0),
        (54, 1.5, "Hop!", [86], 1.5, BOBO_VOICE, 4),
        (56, 0.0, "Woof!", [81], 0.9, BOBO_VOICE, 0),
        (56, 1.0, "Rib-bit!", [84], 0.9, MIMI_VOICE, 0),
        (56, 2.0, "Tweet!", [86], 0.9, BOBO_VOICE, 4),
        (56, 3.0, "Meow!", [88], 0.9, MIMI_VOICE, 4),
        (58, 0.0, "Best", [84], 0.9, MIMI_VOICE, 4),
        (58, 1.0, "friends", [81], 0.9, BOBO_VOICE, 4),
        (58, 2.0, "play!", [86], 1.8, MIMI_VOICE, 4),
        (60, 0.5, "Ev-ery-bo-dy", [81, 84, 86], 1.8, MIMI_VOICE, 4),
        (61, 0.5, "dance!", [86], 1.8, BOBO_VOICE, 4),

        # All-Animal Chorus Key-up G Major (64-74)
        (64, 0.0, "Woof! Rib-bit!", [83, 86], 1.7, BOBO_VOICE, 4),
        (64, 2.0, "Tweet! Meow!", [86, 88], 1.7, MIMI_VOICE, 4),
        (66, 0.0, "An-i-mal", [83, 86], 1.6, MIMI_VOICE, 4),
        (66, 2.0, "par-ty!", [88, 86], 1.6, BOBO_VOICE, 4),
        (68, 0.0, "Dance", [86], 0.9, BOBO_VOICE, 4),
        (68, 1.0, "and", [84], 0.8, MIMI_VOICE, 0),
        (68, 2.0, "sing!", [83], 1.8, MIMI_VOICE, 4),
        (70, 0.0, "Hap-py", [83, 86], 1.5, MIMI_VOICE, 4),
        (70, 2.0, "friends!", [88], 1.8, BOBO_VOICE, 4),
        (72, 0.5, "Hoo-ray!", [86, 88], 2.2, MIMI_VOICE, 4),
    ]
    _add_song_section(mixer, 390.0, c3_bpm, c3_chords, c3_sing, style="ukulele_pop", finale_bar=64, bgm_gain=0.44)
    for b_j in [20 * 4, 21 * 4, 26 * 4, 54 * 4]:
        mixer.add_mono(jump_s, 390.0 + b_j * c3_beat, gain=0.68)
    mixer.add_mono(sparkle_s, 390.0 + 32 * 4 * c3_beat, gain=0.55)
    mixer.add_mono(fanfare_s, 390.0 + 64 * 4 * c3_beat, gain=0.60)

    # =========================================================================
    # 8:55 - 9:25  SURPRISE HOOK @ 9:00 + DIALOGUE 4 (30s)
    # =========================================================================
    d4_lines = [
        (0.8,  "bobo", "Wow! Look! A magic music stage!", "fanfare"),
        (5.5,  "mimi", "The lights are shining so bright!", "sparkle"),
        (11.0, "bobo", "Let's move our whole body!", "jump"),
        (16.0, "mimi", "Touch your head, ears, paws, tummy, and feet!", "clap"),
        (22.5, "bobo", "Ready to dance? Here we go!", "fanfare"),
    ]
    _add_dialogue_section(mixer, 535.0, 30.0, d4_lines, ["C", "G", "Am", "F"] * 4)

    # =========================================================================
    # 9:25 - 11:25  CORNER 4: MOVE YOUR BODY DANCE (120s -> 64 bars @ 128 BPM)
    # =========================================================================
    c4_bpm = 128.0  # 1 bar = 1.875s -> 64 bars = 120.0s!
    c4_beat = 60.0 / c4_bpm
    c4_chords = (
        ["C", "G", "Am", "F"] * 4    # 0..15: Intro + Head & Ears
        + ["C", "F", "G", "C"] * 4   # 16..31: Paws & Tummy
        + ["Am", "F", "G", "C"] * 4  # 32..47: Feet & Whole Body Shake
        + ["D", "G", "A", "D"] * 4   # 48..63: Key-up Fast Energy Finale!
    )
    c4_sing = [
        # Intro (0-3)
        (0, 0.5, "Move", [76], 1.0, MIMI_VOICE, 0),
        (0, 1.8, "your bo-dy!", [79, 81, 84], 1.8, BOBO_VOICE, 4),
        (2, 0.5, "Dance", [79], 1.0, MIMI_VOICE, 0),
        (2, 1.8, "with us!", [81, 84], 1.8, BOBO_VOICE, 4),

        # Head & Ears (4-15)
        (4, 0.0, "Touch", [76], 0.8, MIMI_VOICE, 0),
        (4, 1.0, "your", [79], 0.8, MIMI_VOICE, 0),
        (4, 2.0, "HEAD!", [84], 1.6, MIMI_VOICE, 4),
        (6, 0.0, "Nod,", [79], 0.9, BOBO_VOICE, 0),
        (6, 1.0, "nod,", [81], 0.9, BOBO_VOICE, 0),
        (6, 2.0, "nod!", [84], 1.6, MIMI_VOICE, 4),
        (8, 0.0, "Wig-gle", [76, 79], 1.4, BOBO_VOICE, 0),
        (8, 1.8, "your EARS!", [81, 84], 1.8, BOBO_VOICE, 4),
        (10, 0.0, "Flop,", [81], 0.9, BOBO_VOICE, 0),
        (10, 1.0, "flop,", [79], 0.9, MIMI_VOICE, 0),
        (10, 2.0, "flop!", [84], 1.6, BOBO_VOICE, 4),
        (12, 0.0, "Head", [79], 0.9, MIMI_VOICE, 0),
        (12, 1.0, "and", [81], 0.8, BOBO_VOICE, 0),
        (12, 2.0, "ears!", [84], 1.6, MIMI_VOICE, 4),
        (14, 0.5, "Yay!", [86], 2.0, BOBO_VOICE, 4),

        # Paws & Tummy (16-31)
        (16, 0.0, "Wave", [76], 0.9, MIMI_VOICE, 0),
        (16, 1.0, "your", [79], 0.8, MIMI_VOICE, 0),
        (16, 2.0, "PAWS!", [84], 1.6, MIMI_VOICE, 4),
        (18, 0.0, "Clap,", [79], 0.9, MIMI_VOICE, 0),
        (18, 1.0, "clap,", [81], 0.9, BOBO_VOICE, 0),
        (18, 2.0, "clap!", [84], 1.6, MIMI_VOICE, 4),
        (20, 0.0, "Pat", [76], 0.9, BOBO_VOICE, 0),
        (20, 1.0, "your", [79], 0.8, BOBO_VOICE, 0),
        (20, 2.0, "TUM-MY!", [81, 79], 1.6, BOBO_VOICE, 4),
        (22, 0.0, "Pat,", [79], 0.9, MIMI_VOICE, 0),
        (22, 1.0, "pat,", [76], 0.9, BOBO_VOICE, 0),
        (22, 2.0, "pat!", [79], 1.6, MIMI_VOICE, 4),
        (24, 0.0, "Paws", [81], 0.9, MIMI_VOICE, 0),
        (24, 1.0, "up", [84], 0.8, BOBO_VOICE, 0),
        (24, 2.0, "high!", [86], 1.6, MIMI_VOICE, 4),
        (26, 0.0, "Shake,", [84], 0.9, BOBO_VOICE, 0),
        (26, 1.0, "shake,", [81], 0.9, MIMI_VOICE, 0),
        (26, 2.0, "shake!", [84], 1.6, BOBO_VOICE, 4),
        (28, 0.0, "Paws", [79], 0.9, MIMI_VOICE, 0),
        (28, 1.0, "and", [81], 0.8, BOBO_VOICE, 0),
        (28, 2.0, "tum-my!", [84, 79], 1.6, MIMI_VOICE, 4),
        (30, 0.5, "So fun!", [84, 86], 2.0, BOBO_VOICE, 4),

        # Feet & Whole Body (32-47)
        (32, 0.0, "Tap", [81], 0.9, BOBO_VOICE, 0),
        (32, 1.0, "your", [79], 0.8, BOBO_VOICE, 0),
        (32, 2.0, "FEET!", [84], 1.6, MIMI_VOICE, 4),
        (34, 0.0, "Stomp,", [79], 0.9, MIMI_VOICE, 0),
        (34, 1.0, "stomp,", [76], 0.9, BOBO_VOICE, 0),
        (34, 2.0, "stomp!", [79], 1.6, MIMI_VOICE, 4),
        (36, 0.0, "Jump", [81], 0.9, BOBO_VOICE, 0),
        (36, 1.0, "up", [84], 0.8, MIMI_VOICE, 0),
        (36, 2.0, "high!", [86], 1.6, BOBO_VOICE, 4),
        (38, 0.0, "Spin", [84], 0.9, MIMI_VOICE, 0),
        (38, 1.0, "a-round!", [81, 79], 1.6, BOBO_VOICE, 4),
        (40, 0.0, "Head,", [76], 0.8, MIMI_VOICE, 0),
        (40, 1.0, "ears,", [79], 0.8, BOBO_VOICE, 0),
        (40, 2.0, "paws,", [81], 0.8, MIMI_VOICE, 0),
        (40, 3.0, "feet!", [84], 0.9, BOBO_VOICE, 4),
        (42, 0.0, "Shake", [81], 0.9, MIMI_VOICE, 0),
        (42, 1.0, "your", [84], 0.8, BOBO_VOICE, 0),
        (42, 2.0, "bo-dy!", [86, 84], 1.6, MIMI_VOICE, 4),
        (44, 0.0, "Fast-er", [81, 84], 1.5, BOBO_VOICE, 4),
        (44, 2.0, "now!", [86], 1.6, MIMI_VOICE, 4),
        (46, 0.5, "Here we go!", [84, 86], 2.0, MIMI_VOICE, 4),

        # Energy Finale D Major (48-63)
        (48, 0.0, "Head!", [81], 0.8, MIMI_VOICE, 4),
        (48, 1.0, "Ears!", [83], 0.8, BOBO_VOICE, 4),
        (48, 2.0, "Paws!", [85], 0.8, MIMI_VOICE, 4),
        (48, 3.0, "Feet!", [86], 0.9, BOBO_VOICE, 4),
        (50, 0.0, "Jump!", [86], 0.9, BOBO_VOICE, 4),
        (50, 1.0, "Clap!", [83], 0.9, MIMI_VOICE, 4),
        (50, 2.0, "Spin!", [86], 1.6, MIMI_VOICE, 4),
        (52, 0.0, "Head!", [81], 0.8, BOBO_VOICE, 4),
        (52, 1.0, "Ears!", [83], 0.8, MIMI_VOICE, 4),
        (52, 2.0, "Paws!", [85], 0.8, BOBO_VOICE, 4),
        (52, 3.0, "Feet!", [86], 0.9, MIMI_VOICE, 4),
        (54, 0.0, "Move", [86], 0.9, MIMI_VOICE, 4),
        (54, 1.0, "your", [85], 0.8, BOBO_VOICE, 0),
        (54, 2.0, "bo-dy!", [83, 86], 1.6, MIMI_VOICE, 4),
        (56, 0.0, "Dance,", [86], 0.9, MIMI_VOICE, 4),
        (56, 1.0, "dance,", [85], 0.9, BOBO_VOICE, 4),
        (56, 2.0, "dance!", [88], 1.8, MIMI_VOICE, 4),
        (58, 0.5, "You", [83], 0.9, MIMI_VOICE, 4),
        (58, 1.8, "rock!", [86], 1.8, BOBO_VOICE, 4),
        (60, 0.5, "Yay!", [86], 1.8, MIMI_VOICE, 4),
        (62, 0.5, "Hoo-ray!", [88, 86], 2.2, BOBO_VOICE, 4),
    ]
    _add_song_section(mixer, 565.0, c4_bpm, c4_chords, c4_sing, finale_bar=48, bgm_gain=0.45)
    for b_c in [18 * 4, 18 * 4 + 1, 18 * 4 + 2, 50 * 4 + 1]:
        mixer.add_mono(clap_s, 565.0 + b_c * c4_beat, gain=0.75)
    for b_st in [34 * 4, 34 * 4 + 1, 34 * 4 + 2]:
        mixer.add_mono(stomp_s, 565.0 + b_st * c4_beat, gain=0.72)
    for b_jp in [36 * 4, 50 * 4]:
        mixer.add_mono(jump_s, 565.0 + b_jp * c4_beat, gain=0.70)
    for b_sp in [38 * 4, 50 * 4 + 2]:
        mixer.add_mono(spin_s, 565.0 + b_sp * c4_beat, gain=0.68)
    mixer.add_mono(fanfare_s, 565.0 + 48 * 4 * c4_beat, gain=0.62)

    # =========================================================================
    # 11:25 - 12:00  ALL-FRIENDS FINALE & GOODBYE (35s)
    # =========================================================================
    d5_lines = [
        (1.0,  "mimi", "Yay! What a fun rainbow day!", "fanfare"),
        (6.0,  "bobo", "We danced with colors, counted one to five!", "sparkle"),
        (12.0, "mimi", "Played with puppy, frog, and bird!", "pop"),
        (17.5, "bobo", "And moved our whole body together!", "clap"),
        (23.0, "mimi", "You did a super job today!", "sparkle"),
        (28.0, "bobo", "Bye bye friends! See you next time!", "fanfare"),
    ]
    _add_dialogue_section(mixer, 685.0, 35.0, d5_lines, ["D", "G", "A", "D"] * 4 + ["D", "G"])

    mixer.save_wav(OUT_WAV)


# ---------------------------------------------------------------------------
# Frame Renderer (5-Layer Parallax + Continuous Eased Camera + Full 24fps!)
# ---------------------------------------------------------------------------
CAM_MODES = ["dolly_in", "pan_right", "dolly_out", "pan_left", "closeup_rise"]


def render_frame(bank: AssetBank, t: float, f_big, f_sub, f_num):
    """Render a single 24fps frame with 5-layer depth parallax & continuous eased camera."""
    S = H / 1080.0
    paste_sprite_orig = globals()["paste_sprite"]
    draw_pop_badge_orig = globals()["draw_pop_badge"]

    # Determine continuous 2.5s cut clock so camera & transitions never freeze
    cut_dur = 2.5
    cut_idx = int(t / cut_dur)
    cut_t = t - cut_idx * cut_dur
    cam = smooth_camera(t, cut_t, cut_dur, mode=CAM_MODES[cut_idx % len(CAM_MODES)])

    beat_p = (t * 2.1) % 1.0
    bounce_g = abs(math.sin(t * 2.1 * math.pi)) * S
    breath = 1.0 + 0.022 * math.sin(t * 4.0)

    def ps(canvas, sprite, cx, cy, height_px, **kw):
        kw.setdefault("bank", bank)
        kw.setdefault("cam", cam)
        kw.setdefault("parallax", 1.42)
        return paste_sprite_orig(canvas, sprite, cx, cy, height_px * S * breath, **kw)

    def badge(canvas, text, cx, cy, font, bg_color, **kw):
        kw.setdefault("t", t)
        kw.setdefault("cut_t", cut_t)
        return draw_pop_badge_orig(canvas, text, cx, cy * S, font, bg_color, **kw)

    all_props = ["prop_red_apple", "prop_blue_balloon", "prop_yellow_star", "prop_green_leaf"]

    def finish_scene(bg, props, seed, palette=None, accent=(255, 250, 210)):
        draw_parallax_floating_layer(bg, bank, cam, t, props, layer="front", seed=seed, palette=palette)
        draw_confetti_and_sparkles(bg, t, seed=seed + 50, count=20, palette=palette, cam=cam)
        apply_cut_transition(bg, cut_t, trans_dur=0.20, accent_color=accent)
        return bg

    # =========================================================================
    # 0:00 - 0:30  COLD-OPEN HIGHLIGHT PREVIEW
    # =========================================================================
    if t < 30.0:
        cut = int(t / 2.5) % 6
        if cut == 0:
            bg = bank.bg_with_camera("bg_park_rainbow_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=1)
            ps(bg, bank.char("mimi_jump_blue"), W * 0.36, H * 0.89 - bounce_g * 95, 500, angle_deg=math.sin(t * 6) * 8)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 95, 520, flip_x=True, angle_deg=-math.sin(t * 6) * 8)
            finish_scene(bg, all_props, seed=1)
            badge(bg, "RAINBOW PLAYTIME!", W * 0.5, 118, f_big, (255, 86, 120))
        elif cut == 1:
            bg = bank.bg_with_camera("bg_red_world_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_red_apple"], layer="back", seed=2)
            draw_stomp_burst(bg, W * 0.38, H * 0.89, beat_p, (255, 65, 65), cam=cam)
            ps(bg, bank.char("mimi_stomp_red"), W * 0.38, H * 0.89, 530, squash_x=1.12, squash_y=0.90)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.65, H * 0.89 - bounce_g * 75, 510, flip_x=True)
            finish_scene(bg, ["prop_red_apple"], seed=2, accent=(255, 165, 165))
            badge(bg, "COLORS DANCE!", W * 0.5, 118, f_big, (238, 56, 56))
        elif cut == 2:
            bg = bank.bg_with_camera("bg_numbers_meadow_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star"], layer="back", seed=3)
            ps(bg, bank.char("mimi_happy_wave"), W * 0.24, H * 0.89 - bounce_g * 35, 470)
            ps(bg, bank.char("bobo_happy_wave"), W * 0.76, H * 0.89 - bounce_g * 35, 490, flip_x=True)
            for ni in range(5):
                ps(bg, bank.char("prop_yellow_star"), W * (0.34 + ni * 0.08), H * 0.52 - abs(math.sin(t * 5 + ni)) * 35 * S, 145, anchor="center", draw_shadow=False, parallax=1.55)
            finish_scene(bg, ["prop_yellow_star"], seed=3, accent=(255, 240, 150))
            badge(bg, "COUNT 1 - 2 - 3 - 4 - 5!", W * 0.5, 118, f_big, (245, 168, 22))
        elif cut == 3:
            bg = bank.bg_with_camera("bg_animals_farm_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf"], layer="back", seed=4)
            ps(bg, bank.char("animal_puppy"), W * 0.24, H * 0.89 - bounce_g * 45, 420)
            ps(bg, bank.char("animal_frog"), W * 0.50, H * 0.89 - bounce_g * 90, 390)
            ps(bg, bank.char("animal_bird"), W * 0.76, H * 0.52 + math.sin(t * 6) * 40 * S, 330, anchor="center", draw_shadow=False)
            finish_scene(bg, ["prop_green_leaf"], seed=4, accent=(165, 250, 185))
            badge(bg, "ANIMAL FRIENDS!", W * 0.5, 118, f_big, (52, 186, 88))
        elif cut == 4:
            bg = bank.bg_with_camera("bg_body_stage_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star", "prop_blue_balloon"], layer="back", seed=5)
            ps(bg, bank.char("mimi_clap_yellow"), W * 0.36, H * 0.89, 500, angle_deg=math.sin(t * 8) * 10)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 65, 520, flip_x=True)
            finish_scene(bg, ["prop_yellow_star"], seed=5, accent=(165, 225, 255))
            badge(bg, "MOVE YOUR BODY!", W * 0.5, 118, f_big, (38, 152, 245))
        else:
            bg = bank.bg_with_camera("bg_park_rainbow_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=6)
            ps(bg, bank.char("mimi_surprised_excited"), W * 0.36, H * 0.90, 530, angle_deg=math.sin(t * 8) * 6)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.90 - bounce_g * 70, 550, flip_x=True)
            finish_scene(bg, all_props, seed=6)
            badge(bg, "LET'S PLAY!", W * 0.5, 118, f_big, (165, 86, 245))
        return bg

    # =========================================================================
    # 0:30 - 1:10  DIALOGUE 1: WELCOME BANTER
    # =========================================================================
    if t < 70.0:
        lt = t - 30.0
        cut = int(lt / 2.5) % 4
        mimi_talk = (lt < 5.0) or (10.0 <= lt < 15.0) or (20.0 <= lt < 25.0) or (lt >= 30.0)
        bg = bank.bg_with_camera("bg_park_rainbow_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=12)
        if cut == 1:
            ps(bg, bank.char("mimi_happy_wave" if lt < 20 else "mimi_surprised_excited"), W * 0.48, H * 0.91, 600 + (26 if mimi_talk else 0) * bounce_g / max(0.1, S))
        elif cut == 2:
            ps(bg, bank.char("bobo_happy_wave" if lt < 25 else "bobo_dance_excited"), W * 0.52, H * 0.91, 610 + (26 if not mimi_talk else 0) * bounce_g / max(0.1, S), flip_x=True)
        else:
            ps(bg, bank.char("mimi_happy_wave"), W * 0.34, H * 0.89 - (bounce_g * 40 if mimi_talk else 0), 510)
            ps(bg, bank.char("bobo_happy_wave"), W * 0.66, H * 0.89 - (bounce_g * 40 if not mimi_talk else 0), 530, flip_x=True)
        finish_scene(bg, all_props, seed=12)
        banner = "HI! MIMI & BOBO!" if lt < 15 else ("LOOK! RAINBOW COLORS!" if lt < 28 else "LET'S DANCE!")
        badge(bg, banner, W * 0.5, 118, f_sub, (255, 118, 66))
        return bg

    # =========================================================================
    # 1:10 - 3:00  CORNER 1: COLORS DANCE & COLOR QUIZ (110s)
    # =========================================================================
    if t < 180.0:
        lt = t - 70.0
        c1_bar = lt / (4.0 * 60.0 / 122.18)
        sub_cut = int(lt / 2.5) % 3
        if c1_bar < 4:
            bg = bank.bg_with_camera("bg_park_rainbow_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=20)
            ps(bg, bank.char("mimi_happy_wave"), W * 0.35, H * 0.89 - bounce_g * 55, 510)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.65, H * 0.89 - bounce_g * 55, 530, flip_x=True)
            finish_scene(bg, all_props, seed=20)
            badge(bg, "COLORS DANCE!", W * 0.5, 118, f_big, (255, 86, 120))
        elif c1_bar < 12:
            stomp_h = math.exp(-beat_p * 7.0)
            cam.shake_y = stomp_h * 16.0 * S * math.sin(beat_p * 26.0)
            pal = [(255, 70, 70), (255, 190, 90), (255, 130, 140)]
            bg = bank.bg_with_camera("bg_red_world_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_red_apple"], layer="back", seed=21, palette=pal)
            draw_stomp_burst(bg, W * 0.36, H * 0.89, beat_p, (255, 65, 65), cam=cam)
            draw_stomp_burst(bg, W * 0.64, H * 0.89, beat_p, (255, 65, 65), cam=cam)
            sz = 560 if sub_cut == 1 else 505
            ps(bg, bank.char("mimi_stomp_red"), W * 0.36, H * 0.89, sz, squash_x=1 + 0.14 * stomp_h, squash_y=1 - 0.12 * stomp_h, flip_x=(int(t * 2) % 2 == 1))
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - (1 - stomp_h) * 35 * S, sz, flip_x=True)
            finish_scene(bg, ["prop_red_apple"], seed=21, palette=pal, accent=(255, 160, 160))
            badge(bg, "RED! STOMP! STOMP!", W * 0.5, 118, f_big, (238, 56, 56))
        elif c1_bar < 20:
            # BLUE / JUMP — carefully tuned height so ears NEVER overlap top badge!
            cam.pan_y -= 0.08 * (bounce_g / max(0.1, S))
            pal = [(56, 182, 255), (155, 230, 255), (255, 255, 255)]
            bg = bank.bg_with_camera("bg_blue_world_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_blue_balloon"], layer="back", seed=22, palette=pal)
            sz = 510 if sub_cut == 1 else 470
            ps(bg, bank.char("mimi_jump_blue"), W * 0.36, H * 0.90 - bounce_g * 125, sz, squash_x=1.08 - 0.14 * (bounce_g / max(0.1, S)), squash_y=0.92 + 0.14 * (bounce_g / max(0.1, S)))
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.90 - bounce_g * 115, sz, flip_x=True)
            finish_scene(bg, ["prop_blue_balloon"], seed=22, palette=pal, accent=(165, 230, 255))
            badge(bg, "BLUE! JUMP! HIGH!", W * 0.5, 108, f_big, (38, 152, 245))
        elif c1_bar < 28:
            clap_p = math.exp(-beat_p * 8.0)
            pal = [(255, 212, 59), (255, 169, 77), (255, 248, 185)]
            bg = bank.bg_with_camera("bg_yellow_world_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star"], layer="back", seed=23, palette=pal)
            sz = 550 if sub_cut == 1 else 500
            ps(bg, bank.char("mimi_clap_yellow"), W * 0.36, H * 0.89, sz * (1 + 0.06 * clap_p), angle_deg=math.sin(t * 6) * 9)
            ps(bg, bank.char("bobo_happy_wave"), W * 0.64, H * 0.89, sz * (1 + 0.06 * clap_p), flip_x=True, angle_deg=-math.sin(t * 6) * 9)
            finish_scene(bg, ["prop_yellow_star"], seed=23, palette=pal, accent=(255, 240, 150))
            badge(bg, "YELLOW! CLAP! CLAP!", W * 0.5, 118, f_big, (245, 184, 22))
        elif c1_bar < 36:
            tw = math.cos(t * math.pi * 2.3)
            sx = math.copysign(max(0.30, abs(tw)), tw)
            pal = [(72, 213, 108), (170, 245, 130), (255, 235, 110)]
            bg = bank.bg_with_camera("bg_green_world_h", cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf"], layer="back", seed=24, palette=pal)
            sz = 545 if sub_cut == 1 else 500
            ps(bg, bank.char("mimi_spin_green"), W * 0.36, H * 0.89 - bounce_g * 38, sz, squash_x=sx, angle_deg=math.sin(t * 6) * 10)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 38, sz, squash_x=-sx, angle_deg=-math.sin(t * 6) * 10)
            finish_scene(bg, ["prop_green_leaf"], seed=24, palette=pal, accent=(165, 250, 185))
            badge(bg, "GREEN! SPIN! SPIN!", W * 0.5, 118, f_big, (52, 186, 88))
        elif c1_bar < 44:
            q = min(3, int((c1_bar - 36) / 2))
            q_sub = (c1_bar - 36) % 2.0
            q_data = [
                ("bg_red_world_h", "prop_red_apple", "RED!", (238, 56, 56)),
                ("bg_blue_world_h", "prop_blue_balloon", "BLUE!", (38, 152, 245)),
                ("bg_yellow_world_h", "prop_yellow_star", "YELLOW!", (245, 184, 22)),
                ("bg_green_world_h", "prop_green_leaf", "GREEN!", (52, 186, 88)),
            ][q]
            bg = bank.bg_with_camera(q_data[0], cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, [q_data[1]], layer="back", seed=25 + q)
            ps(bg, bank.char("mimi_surprised_excited" if q_sub < 1.0 else "mimi_happy_wave"), W * 0.24, H * 0.89, 480)
            ps(bg, bank.char("bobo_happy_wave" if q_sub < 1.0 else "bobo_dance_excited"), W * 0.76, H * 0.89, 500, flip_x=True)
            prop_sz = 300 if q_sub < 1.0 else 380
            ps(bg, bank.char(q_data[1]), W * 0.50, H * 0.58, prop_sz, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 7) * 14, parallax=1.60)
            finish_scene(bg, [q_data[1]], seed=25 + q)
            label = "WHAT COLOR?" if q_sub < 1.0 else q_data[2]
            badge(bg, label, W * 0.5, 118, f_big, (130, 88, 225) if q_sub < 1.0 else q_data[3])
        else:
            f_cut = int(lt / 1.8) % 5
            f_cfgs = [
                ("bg_red_world_h", "mimi_stomp_red", "bobo_dance_excited", "RED STOMP!", (238, 56, 56), ["prop_red_apple"]),
                ("bg_blue_world_h", "mimi_jump_blue", "bobo_dance_excited", "BLUE JUMP!", (38, 152, 245), ["prop_blue_balloon"]),
                ("bg_yellow_world_h", "mimi_clap_yellow", "bobo_happy_wave", "YELLOW CLAP!", (245, 184, 22), ["prop_yellow_star"]),
                ("bg_green_world_h", "mimi_spin_green", "bobo_dance_excited", "GREEN SPIN!", (52, 186, 88), ["prop_green_leaf"]),
                ("bg_park_rainbow_h", "mimi_happy_wave", "bobo_dance_excited", "YAY! RAINBOW DANCE!", (255, 86, 120), all_props),
            ]
            bg_n, p1, p2, lbl, col, pr = f_cfgs[f_cut]
            bg = bank.bg_with_camera(bg_n, cam, t)
            draw_parallax_floating_layer(bg, bank, cam, t, pr, layer="back", seed=29 + f_cut)
            tw = math.cos(t * 7.5) if f_cut == 3 else 1.0
            sx1 = math.copysign(max(0.35, abs(tw)), tw) if f_cut == 3 else 1.0
            y_off = bounce_g * 95 if f_cut in (1, 4) else 0
            ps(bg, bank.char(p1), W * 0.36, H * 0.89 - y_off, 515, squash_x=sx1)
            ps(bg, bank.char(p2), W * 0.64, H * 0.89 - y_off, 535, flip_x=(f_cut != 3), squash_x=(-sx1 if f_cut == 3 else 1.0))
            finish_scene(bg, pr, seed=29 + f_cut)
            badge(bg, lbl, W * 0.5, 118, f_big, col)
        return bg

    # =========================================================================
    # 3:00 - 3:35  SURPRISE HOOK @ 3:00 + DIALOGUE 2 (Falling Stars & Balloons!)
    # =========================================================================
    if t < 215.0:
        lt = t - 180.0
        bg = bank.bg_with_camera("bg_numbers_meadow_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star", "prop_blue_balloon"], layer="back", seed=35)
        for fi in range(5):
            px = W * (0.16 + fi * 0.17)
            py = ((lt * 130 * S + fi * 190 * S) % (H * 0.72)) + 80 * S
            p_img = bank.char("prop_yellow_star" if fi % 2 == 0 else "prop_blue_balloon")
            ps(bg, p_img, px, py, 160, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 4 + fi) * 22, parallax=1.55)
        ps(bg, bank.char("mimi_surprised_excited" if lt < 18 else "mimi_happy_wave"), W * 0.34, H * 0.90, 515)
        ps(bg, bank.char("bobo_dance_excited"), W * 0.66, H * 0.90 - bounce_g * 50, 535, flip_x=True)
        finish_scene(bg, ["prop_yellow_star", "prop_blue_balloon"], seed=35)
        badge(bg, "WHOA! LOOK UP!" if lt < 15 else "LET'S COUNT 1 TO 5!", W * 0.5, 118, f_big, (255, 152, 38))
        return bg

    # =========================================================================
    # 3:35 - 5:55  CORNER 2: COUNT 1 TO 5 PLAYGROUND SONG (140s)
    # =========================================================================
    if t < 355.0:
        lt = t - 215.0
        bar = lt / 2.0
        bg = bank.bg_with_camera("bg_numbers_meadow_h", cam, t)

        if bar < 4:
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=40)
            ps(bg, bank.char("mimi_happy_wave"), W * 0.35, H * 0.89 - bounce_g * 45, 505)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.65, H * 0.89 - bounce_g * 45, 525, flip_x=True)
            finish_scene(bg, all_props, seed=40)
            badge(bg, "COUNT 1 TO 5!", W * 0.5, 118, f_big, (255, 138, 38))
        elif bar < 16:
            n_show = min(5, max(1, int((bar - 4) / 2) + 1))
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_red_apple"], layer="back", seed=41)
            ps(bg, bank.char("mimi_happy_wave"), W * 0.16, H * 0.90, 430)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.84, H * 0.90, 450, flip_x=True)
            for i in range(n_show):
                ax = W * (0.5 - (n_show - 1) * 0.075 + i * 0.15)
                ay = H * 0.60 - abs(math.sin(t * 5 + i * 0.7)) * 42 * S
                ps(bg, bank.char("prop_red_apple"), ax, ay, 200, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 4 + i) * 14, parallax=1.55)
            finish_scene(bg, ["prop_red_apple"], seed=41)
            badge(bg, f"{n_show} RED APPLES!" if n_show > 1 else "1 RED APPLE!", W * 0.5, 112, f_big, (238, 56, 56))
            badge(bg, str(n_show), W * 0.5, 255, f_num, (255, 198, 38))
        elif bar < 32:
            n_show = min(5, max(1, int((bar - 18) / 2) + 1)) if bar >= 18 else 1
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_blue_balloon"], layer="back", seed=42)
            ps(bg, bank.char("mimi_jump_blue"), W * 0.16, H * 0.90 - bounce_g * 55, 430)
            ps(bg, bank.char("bobo_happy_wave"), W * 0.84, H * 0.90, 450, flip_x=True)
            for i in range(n_show):
                bx = W * (0.5 - (n_show - 1) * 0.075 + i * 0.15)
                by = H * 0.58 + math.sin(t * 3.5 + i) * 32 * S
                ps(bg, bank.char("prop_blue_balloon"), bx, by, 230, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 3 + i) * 10, parallax=1.55)
            finish_scene(bg, ["prop_blue_balloon"], seed=42)
            badge(bg, f"{n_show} BLUE BALLOONS!" if n_show > 1 else "1 BLUE BALLOON!", W * 0.5, 112, f_big, (38, 152, 245))
            badge(bg, str(n_show), W * 0.5, 255, f_num, (72, 198, 255))
        elif bar < 48:
            n_show = min(5, max(1, int((bar - 34) / 2) + 1)) if bar >= 34 else 1
            draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star"], layer="back", seed=43)
            ps(bg, bank.char("mimi_clap_yellow"), W * 0.16, H * 0.90, 430)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.84, H * 0.90, 450, flip_x=True)
            for i in range(n_show):
                sx = W * (0.5 - (n_show - 1) * 0.075 + i * 0.15)
                sy = H * 0.60 + math.cos(t * 4 + i) * 28 * S
                ps(bg, bank.char("prop_yellow_star"), sx, sy, 205, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 5 + i) * 20, parallax=1.55)
            finish_scene(bg, ["prop_yellow_star"], seed=43)
            badge(bg, f"{n_show} SHINY STARS!" if n_show > 1 else "1 SHINY STAR!", W * 0.5, 112, f_big, (245, 178, 22))
            badge(bg, str(n_show), W * 0.5, 255, f_num, (255, 118, 66))
        elif bar < 60:
            n_show = min(5, max(1, int(bar - 49))) if bar >= 50 else 1
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=44)
            ps(bg, bank.char("mimi_jump_blue"), W * 0.36, H * 0.90 - bounce_g * 125, 490)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.90 - bounce_g * 125, 510, flip_x=True)
            finish_scene(bg, all_props, seed=44)
            badge(bg, f"JUMP! {n_show}!", W * 0.5, 115, f_big, (52, 186, 88))
        else:
            draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=45)
            ps(bg, bank.char("mimi_happy_wave"), W * 0.34, H * 0.89 - bounce_g * 70, 520)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.66, H * 0.89 - bounce_g * 70, 540, flip_x=True)
            for i, p_name in enumerate(["prop_red_apple", "prop_blue_balloon", "prop_yellow_star", "prop_green_leaf", "prop_yellow_star"]):
                ps(bg, bank.char(p_name), W * (0.18 + i * 0.16), H * 0.36 + math.sin(t * 5 + i) * 26 * S, 150, anchor="center", draw_shadow=False, parallax=1.55)
            finish_scene(bg, all_props, seed=45)
            badge(bg, "1 - 2 - 3 - 4 - 5! YAY!", W * 0.5, 115, f_big, (255, 86, 120))
        return bg

    # =========================================================================
    # 5:55 - 6:30  SURPRISE HOOK @ 6:00 + DIALOGUE 3 (Animal Sounds Mystery!)
    # =========================================================================
    if t < 390.0:
        lt = t - 355.0
        bg = bank.bg_with_camera("bg_animals_farm_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf", "prop_yellow_star"], layer="back", seed=55)
        ps(bg, bank.char("mimi_surprised_excited"), W * 0.32, H * 0.90, 505)
        ps(bg, bank.char("bobo_happy_wave"), W * 0.68, H * 0.90, 525, flip_x=True)
        if lt > 5.0:
            ps(bg, bank.char("animal_puppy"), W * 0.13, H * 0.74 - abs(math.sin(t * 4)) * 28 * S, 255)
        if lt > 8.0:
            ps(bg, bank.char("animal_frog"), W * 0.50, H * 0.76 - abs(math.sin(t * 5)) * 50 * S, 245)
        if lt > 11.0:
            ps(bg, bank.char("animal_bird"), W * 0.87, H * 0.42 + math.sin(t * 5) * 32 * S, 225, anchor="center", draw_shadow=False)
        finish_scene(bg, ["prop_green_leaf"], seed=55)
        badge(bg, "LISTEN! WHO IS THERE?" if lt < 15 else "ANIMAL FRIENDS!", W * 0.5, 118, f_big, (52, 186, 88))
        return bg

    # =========================================================================
    # 6:30 - 8:55  CORNER 3: HAPPY ANIMAL FRIENDS SONG (145s)
    # =========================================================================
    if t < 535.0:
        lt = t - 390.0
        bar = lt / (4.0 * 60.0 / 124.14)
        cut = int(lt / 2.5) % 3
        bg = bank.bg_with_camera("bg_animals_farm_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, ["prop_green_leaf", "prop_yellow_star"], layer="back", seed=60)

        if bar < 4:
            ps(bg, bank.char("mimi_happy_wave"), W * 0.36, H * 0.89 - bounce_g * 45, 500)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 45, 520, flip_x=True)
            finish_scene(bg, ["prop_green_leaf"], seed=60)
            badge(bg, "ANIMAL FRIENDS SONG!", W * 0.5, 118, f_big, (52, 186, 88))
        elif bar < 16:
            sz = 580 if cut == 1 else 510
            ps(bg, bank.char("animal_puppy"), W * 0.50, H * 0.90 - bounce_g * 65, sz, angle_deg=math.sin(t * 7) * 9, flip_x=(cut == 2))
            if cut != 1:
                ps(bg, bank.char("mimi_clap_yellow"), W * 0.18, H * 0.90, 415)
                ps(bg, bank.char("bobo_happy_wave"), W * 0.82, H * 0.90, 435, flip_x=True)
            finish_scene(bg, ["prop_yellow_star"], seed=61)
            badge(bg, "PUPPY! WOOF! WOOF!", W * 0.5, 118, f_big, (235, 136, 42))
        elif bar < 32:
            sz = 540 if cut == 1 else 470
            ps(bg, bank.char("animal_frog"), W * 0.50, H * 0.90 - bounce_g * 145, sz, squash_x=1.08 - 0.14 * (bounce_g / max(0.1, S)), squash_y=0.92 + 0.16 * (bounce_g / max(0.1, S)))
            if cut != 1:
                ps(bg, bank.char("mimi_jump_blue"), W * 0.18, H * 0.90 - bounce_g * 95, 410)
                ps(bg, bank.char("bobo_dance_excited"), W * 0.82, H * 0.90 - bounce_g * 95, 430, flip_x=True)
            finish_scene(bg, ["prop_green_leaf"], seed=62)
            badge(bg, "FROG! RIBBIT! HOP!", W * 0.5, 112, f_big, (52, 186, 88))
        elif bar < 48:
            sz = 500 if cut == 1 else 430
            bx = W * 0.50 + math.sin(t * 2.2) * 170 * S
            by = H * 0.55 + math.cos(t * 4.5) * 65 * S
            ps(bg, bank.char("animal_bird"), bx, by, sz, anchor="center", draw_shadow=False, angle_deg=math.sin(t * 6) * 14, flip_x=(math.cos(t * 2.2) < 0))
            if cut != 1:
                ps(bg, bank.char("mimi_surprised_excited"), W * 0.20, H * 0.90, 415)
                ps(bg, bank.char("bobo_happy_wave"), W * 0.80, H * 0.90, 435, flip_x=True)
            finish_scene(bg, ["prop_blue_balloon"], seed=63)
            badge(bg, "BIRD! TWEET! FLY!", W * 0.5, 115, f_big, (38, 152, 245))
        elif bar < 64:
            ps(bg, bank.char("mimi_happy_wave" if bar < 56 else "mimi_spin_green"), W * 0.36, H * 0.89 - bounce_g * 70, 520)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 95, 540, flip_x=True)
            finish_scene(bg, all_props, seed=64)
            lbl = "KITTY! MEOW!" if bar < 52 else ("BUNNY! HOP! HOP!" if bar < 56 else "ALL FRIENDS DANCE!")
            badge(bg, lbl, W * 0.5, 115, f_big, (255, 86, 120))
        else:
            ps(bg, bank.char("animal_puppy"), W * 0.14, H * 0.90 - bounce_g * 55, 375)
            ps(bg, bank.char("mimi_jump_blue"), W * 0.34, H * 0.90 - bounce_g * 80, 430)
            ps(bg, bank.char("animal_frog"), W * 0.50, H * 0.90 - bounce_g * 105, 355)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.68, H * 0.90 - bounce_g * 80, 445, flip_x=True)
            ps(bg, bank.char("animal_bird"), W * 0.86, H * 0.50 + math.sin(t * 6) * 40 * S, 315, anchor="center", draw_shadow=False)
            finish_scene(bg, all_props, seed=65)
            badge(bg, "HAPPY ANIMAL PARTY!", W * 0.5, 115, f_big, (255, 138, 38))
        return bg

    # =========================================================================
    # 8:55 - 9:25  SURPRISE HOOK @ 9:00 + DIALOGUE 4 (Magic Music Stage!)
    # =========================================================================
    if t < 565.0:
        lt = t - 535.0
        bg = bank.bg_with_camera("bg_body_stage_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, ["prop_yellow_star", "prop_blue_balloon"], layer="back", seed=75)
        ps(bg, bank.char("mimi_surprised_excited" if lt < 14 else "mimi_clap_yellow"), W * 0.36, H * 0.89, 515)
        ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 55, 535, flip_x=True)
        finish_scene(bg, ["prop_yellow_star"], seed=75)
        badge(bg, "WOW! A MUSIC STAGE!" if lt < 15 else "MOVE YOUR BODY!", W * 0.5, 115, f_big, (165, 86, 245))
        return bg

    # =========================================================================
    # 9:25 - 11:25  CORNER 4: MOVE YOUR BODY DANCE (120s)
    # =========================================================================
    if t < 685.0:
        lt = t - 565.0
        bar = lt / 1.875
        cut = int(lt / 2.5) % 3
        bg = bank.bg_with_camera("bg_body_stage_h", cam, t)
        draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=80)

        if bar < 4:
            ps(bg, bank.char("mimi_happy_wave"), W * 0.36, H * 0.89 - bounce_g * 45, 505)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 45, 525, flip_x=True)
            finish_scene(bg, all_props, seed=80)
            badge(bg, "MOVE YOUR BODY!", W * 0.5, 115, f_big, (165, 86, 245))
        elif bar < 16:
            sz = 555 if cut == 1 else 505
            tilt = math.sin(t * 8) * 14
            ps(bg, bank.char("mimi_surprised_excited" if bar >= 8 else "mimi_happy_wave"), W * 0.36, H * 0.89, sz, angle_deg=tilt)
            ps(bg, bank.char("bobo_happy_wave"), W * 0.64, H * 0.89, sz, flip_x=True, angle_deg=-tilt)
            finish_scene(bg, ["prop_yellow_star"], seed=81)
            badge(bg, "TOUCH YOUR HEAD!" if bar < 8 else "WIGGLE YOUR EARS!", W * 0.5, 115, f_big, (255, 86, 120))
        elif bar < 32:
            sz = 555 if cut == 1 else 505
            ps(bg, bank.char("mimi_clap_yellow"), W * 0.36, H * 0.89 - bounce_g * 40, sz, angle_deg=math.sin(t * 7) * 10)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 40, sz, flip_x=True)
            finish_scene(bg, ["prop_yellow_star", "prop_red_apple"], seed=82)
            lbl = "WAVE YOUR PAWS!" if bar < 20 else ("PAT YOUR TUMMY!" if bar < 26 else "SHAKE! SHAKE!")
            badge(bg, lbl, W * 0.5, 115, f_big, (245, 168, 22))
        elif bar < 48:
            sz = 530 if cut == 1 else 490
            if bar < 36:
                ps(bg, bank.char("mimi_stomp_red"), W * 0.36, H * 0.89, sz, flip_x=(int(t * 3) % 2 == 1))
                ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 65, sz, flip_x=True)
                lbl = "TAP YOUR FEET!"
            elif bar < 40:
                ps(bg, bank.char("mimi_jump_blue"), W * 0.36, H * 0.90 - bounce_g * 120, sz)
                ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.90 - bounce_g * 120, sz, flip_x=True)
                lbl = "JUMP UP HIGH!"
            else:
                tw = math.cos(t * 7.5)
                sx = math.copysign(max(0.32, abs(tw)), tw)
                ps(bg, bank.char("mimi_spin_green"), W * 0.36, H * 0.89 - bounce_g * 45, sz, squash_x=sx)
                ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.89 - bounce_g * 45, sz, squash_x=-sx)
                lbl = "SHAKE YOUR BODY!"
            finish_scene(bg, ["prop_blue_balloon", "prop_green_leaf"], seed=83)
            badge(bg, lbl, W * 0.5, 115, f_big, (38, 152, 245))
        else:
            poses = ["mimi_happy_wave", "mimi_clap_yellow", "mimi_jump_blue", "mimi_spin_green"]
            m_pose = poses[int(t * 1.4) % 4]
            ps(bg, bank.char(m_pose), W * 0.36, H * 0.90 - bounce_g * 95, 515, angle_deg=math.sin(t * 9) * 11)
            ps(bg, bank.char("bobo_dance_excited"), W * 0.64, H * 0.90 - bounce_g * 95, 535, flip_x=True, angle_deg=-math.sin(t * 9) * 11)
            finish_scene(bg, all_props, seed=84)
            badge(bg, "HEAD! EARS! PAWS! FEET!", W * 0.5, 115, f_big, (52, 186, 88))
        return bg

    # =========================================================================
    # 11:25 - 12:00  ALL-FRIENDS GRAND FINALE & GOODBYE (35s)
    # =========================================================================
    lt = t - 685.0
    bg = bank.bg_with_camera("bg_park_rainbow_h", cam, t)
    draw_parallax_floating_layer(bg, bank, cam, t, all_props, layer="back", seed=95)
    ps(bg, bank.char("animal_puppy"), W * 0.14, H * 0.90 - bounce_g * 50, 380)
    ps(bg, bank.char("mimi_happy_wave"), W * 0.34, H * 0.90 - bounce_g * 70, 465, angle_deg=math.sin(t * 5) * 6)
    ps(bg, bank.char("animal_frog"), W * 0.50, H * 0.90 - bounce_g * 95, 355)
    ps(bg, bank.char("bobo_happy_wave"), W * 0.68, H * 0.90 - bounce_g * 70, 485, flip_x=True, angle_deg=-math.sin(t * 5) * 6)
    ps(bg, bank.char("animal_bird"), W * 0.86, H * 0.48 + math.sin(t * 5) * 38 * S, 315, anchor="center", draw_shadow=False)
    finish_scene(bg, all_props, seed=95)
    badge(bg, "YOU DID GREAT!" if lt < 22 else "BYE BYE! SEE YOU SOON!", W * 0.5, 115, f_big, (255, 86, 120))
    return bg


def _render_chunk(args):
    chunk_idx, start_sec, end_sec, chunk_mp4 = args
    if os.path.exists(chunk_mp4) and os.path.getsize(chunk_mp4) > 500_000:
        print(f"[Pilot] Chunk {chunk_idx} already exists, reusing: {chunk_mp4}", flush=True)
        return chunk_mp4

    global W, H
    # TRUE 24fps full-motion (zero frame duplication!) at 960x540 -> crisp Lanczos 1920x1080 + preset veryfast
    rw, rh = 960, 540
    W, H = rw, rh
    bank = AssetBank(rw, rh)
    f_big = bank.font(42)
    f_sub = bank.font(33)
    f_num = bank.font(54)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{rw}x{rh}", "-r", str(FPS), "-i", "-",
        "-vf", "scale=1920:1080:flags=lanczos",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-maxrate", "920k", "-bufsize", "1840k",
        "-pix_fmt", "yuv420p",
        chunk_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_frames = int(round((end_sec - start_sec) * FPS))
    for i in range(n_frames):
        t = start_sec + i / FPS
        frame = render_frame(bank, t, f_big, f_sub, f_num)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"Chunk {chunk_idx} ffmpeg failed: {ret}")
    print(f"[Pilot] Chunk {chunk_idx} DONE ({start_sec:.0f}s..{end_sec:.0f}s)", flush=True)
    return chunk_mp4


def render_video_parallel():
    print("[Pilot] Rendering 12-minute 1920x1080 TRUE 24fps 5-layer parallax video in 8 resumable chunks...", flush=True)
    step = 90.0
    tasks = []
    for idx in range(8):
        s = idx * step
        e = min(TOTAL_SEC, (idx + 1) * step)
        tasks.append((idx, s, e, os.path.join(REPO_DIR, "output", f"_pilot24_part{idx}.mp4")))

    with ProcessPoolExecutor(max_workers=2) as ex:
        chunk_files = list(ex.map(_render_chunk, tasks))

    concat_txt = os.path.join(REPO_DIR, "output", "_pilot_concat.txt")
    with open(concat_txt, "w") as f:
        for cf in chunk_files:
            f.write(f"file '{cf}'\n")

    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-i", OUT_WAV,
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "112k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart",
            OUT_MP4,
        ],
        check=True,
    )
    for tmp in chunk_files + [concat_txt]:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(f"[Pilot] DONE: {OUT_MP4}", flush=True)


if __name__ == "__main__":
    if not os.path.exists(OUT_WAV) or os.path.getsize(OUT_WAV) < 10_000_000:
        build_audio()
    else:
        print(f"[Pilot] Reusing existing audio: {OUT_WAV}", flush=True)
    render_video_parallel()
