#!/usr/bin/env python3
"""Bright singing-voice synthesizer (edge-tts + Praat PSOLA melody mapping),
real-instrument MIDI->FluidSynth BGM generator, and playful kids SFX engine."""
import asyncio
import hashlib
import math
import os
import subprocess
import tempfile
import numpy as np
import soundfile as sf
from scipy import signal
import edge_tts
import parselmouth
from parselmouth.praat import call as praat_call
from midiutil import MIDIFile

SR = 44100
SOUNDFONT_CANDIDATES = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf3/default-GM.sf3",
    "/usr/share/sounds/sf2/TimGM6mb.sf2",
]

CACHE_DIR = "/home/antigravity/plainfield-dev/kids-youtube-proto/audio/tts_cache"
os.makedirs(CACHE_DIR, exist_ok=True)


def get_soundfont() -> str:
    for path in SOUNDFONT_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("No GM soundfont found")


def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


async def _gen_tts_async(text: str, voice: str, rate: str, pitch: str, out_mp3: str):
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(out_mp3)


def synthesize_raw_tts(text: str, voice: str = "en-US-AnaNeural", rate: str = "+10%", pitch: str = "+6Hz") -> np.ndarray:
    """Generate cached mono float32 audio at SR using edge-tts with robust retry."""
    import time
    key = hashlib.md5(f"{voice}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()
    wav_path = os.path.join(CACHE_DIR, f"{key}.wav")
    if not os.path.exists(wav_path):
        mp3_path = os.path.join(CACHE_DIR, f"{key}.mp3")
        last_err = None
        for attempt in range(5):
            try:
                asyncio.run(_gen_tts_async(text, voice, rate, pitch, mp3_path))
                if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 100:
                    break
            except Exception as exc:
                last_err = exc
                time.sleep(0.8 * (attempt + 1))
        else:
            raise RuntimeError(f"edge-tts failed after 5 attempts for '{text}': {last_err}")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3_path, "-ar", str(SR), "-ac", "1", wav_path],
            check=True,
        )
        if os.path.exists(mp3_path):
            os.remove(mp3_path)
    audio, sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    return trim_silence(audio)


def trim_silence(audio: np.ndarray, thresh: float = 0.015, pad_ms: float = 18.0) -> np.ndarray:
    if len(audio) == 0:
        return audio
    env = np.abs(audio)
    peak = env.max()
    if peak < 1e-5:
        return audio
    idx = np.where(env > peak * thresh)[0]
    if len(idx) == 0:
        return audio
    pad = int(SR * pad_ms / 1000.0)
    s = max(0, idx[0] - pad)
    e = min(len(audio), idx[-1] + pad)
    return audio[s:e]


def sing_word_on_notes(
    text: str,
    midi_notes: list,
    target_dur: float,
    voice: str = "en-US-AnaNeural",
    vibrato_cents: float = 16.0,
    double_track: bool = True,
    harmony_semitones: int = 0,
) -> np.ndarray:
    """Turn bright child neural voice into an expressive singing vocal mapped onto exact MIDI notes via Praat PSOLA."""
    raw = synthesize_raw_tts(text, voice=voice, rate="+8%", pitch="+8Hz")
    if len(raw) < int(0.04 * SR):
        return np.zeros(max(1, int(target_dur * SR)), dtype=np.float32)

    snd = parselmouth.Sound(raw.astype(np.float64), sampling_frequency=SR)
    orig_dur = snd.get_total_duration()

    # Clamp extreme stretch so consonants stay crisp and natural
    stretch = np.clip(target_dur / max(orig_dur, 0.08), 0.62, 1.85)
    manip = praat_call(snd, "To Manipulation", 0.008, 120, 750)

    # Build DurationTier for natural rhythmic alignment
    dur_tier = praat_call(manip, "Extract duration tier")
    praat_call(dur_tier, "Remove points between", 0.0, orig_dur)
    praat_call(dur_tier, "Add point", 0.0, float(stretch))
    praat_call(dur_tier, "Add point", orig_dur, float(stretch))
    praat_call([manip, dur_tier], "Replace duration tier")

    # Build PitchTier with melody notes, gentle scoop-in, and cheerful singing vibrato
    pitch_tier = praat_call(manip, "Extract pitch tier")
    praat_call(pitch_tier, "Remove points between", 0.0, orig_dur)

    n_notes = len(midi_notes)
    steps = max(24, int(orig_dur * 100))
    for i in range(steps + 1):
        frac = i / steps
        t = frac * orig_dur
        note_idx = min(n_notes - 1, int(frac * n_notes))
        local_frac = (frac * n_notes) - note_idx
        base_midi = float(midi_notes[note_idx])

        # Gentle cheerful scoop-in on first 12% of phrase
        scoop = -1.1 * (1.0 - frac / 0.12) if frac < 0.12 else 0.0
        # Slight bright lift on final note tail
        tail_lift = 0.25 * max(0.0, (frac - 0.85) / 0.15)
        # Musical vibrato that blooms after attack
        vib_env = min(1.0, max(0.0, (local_frac - 0.15) / 0.35))
        vib_semi = (vibrato_cents / 100.0) * vib_env * math.sin(2.0 * math.pi * 5.6 * (t * stretch))

        hz = midi_to_hz(base_midi + scoop + tail_lift + vib_semi)
        hz = float(np.clip(hz, 150.0, 720.0))
        praat_call(pitch_tier, "Add point", t, hz)

    praat_call([manip, pitch_tier], "Replace pitch tier")
    resynth = praat_call(manip, "Get resynthesis (overlap-add)")
    lead = resynth.values[0].astype(np.float32)

    # Normalize & brighten vocal EQ
    lead = brighten_vocal(lead)

    # Optional unison double-track + harmony for cheerful kids-chorus energy
    out = lead.copy()
    if double_track:
        # Subtle detuned double (+9 cents, 11ms delay)
        dbl = _pitch_shift_fast(lead, 0.09)
        delay_s = int(0.011 * SR)
        dbl_padded = np.zeros(len(out) + delay_s, dtype=np.float32)
        dbl_padded[delay_s : delay_s + len(dbl)] = dbl * 0.38
        out_padded = np.zeros(len(dbl_padded), dtype=np.float32)
        out_padded[: len(out)] = out
        out = out_padded + dbl_padded

    if harmony_semitones != 0:
        harm = _pitch_shift_fast(lead, float(harmony_semitones)) * 0.30
        n = min(len(out), len(harm))
        out[:n] += harm[:n]

    # Smooth fade in/out to avoid any clicks
    fade_in = min(int(0.012 * SR), len(out) // 4)
    fade_out = min(int(0.025 * SR), len(out) // 4)
    if fade_in > 1:
        out[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 1:
        out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    peak = np.abs(out).max()
    if peak > 1e-5:
        out = out / peak * 0.88
    return out


def speak_cheerful_line(
    text: str,
    voice: str = "en-US-AnaNeural",
    pitch_shift_semi: float = 0.5,
    rate: str = "+6%",
) -> np.ndarray:
    """Generate bright, expressive spoken dialogue line for character banter."""
    raw = synthesize_raw_tts(text, voice=voice, rate=rate, pitch="+10Hz")
    if len(raw) < int(0.04 * SR):
        return np.zeros(int(0.1 * SR), dtype=np.float32)
    if abs(pitch_shift_semi) > 0.05:
        snd = parselmouth.Sound(raw.astype(np.float64), sampling_frequency=SR)
        manip = praat_call(snd, "To Manipulation", 0.01, 120, 750)
        pt = praat_call(manip, "Extract pitch tier")
        praat_call(pt, "Multiply frequencies", 0.0, snd.get_total_duration(), 2.0 ** (pitch_shift_semi / 12.0))
        praat_call([manip, pt], "Replace pitch tier")
        raw = praat_call(manip, "Get resynthesis (overlap-add)").values[0].astype(np.float32)
    out = brighten_vocal(raw)
    peak = np.abs(out).max()
    if peak > 1e-5:
        out = out / peak * 0.85
    return out


def _pitch_shift_fast(audio: np.ndarray, semitones: float) -> np.ndarray:
    """Quick resample-based pitch shift keeping approximate length via Praat for clean tone."""
    snd = parselmouth.Sound(audio.astype(np.float64), sampling_frequency=SR)
    manip = praat_call(snd, "To Manipulation", 0.01, 120, 750)
    pt = praat_call(manip, "Extract pitch tier")
    praat_call(pt, "Multiply frequencies", 0.0, snd.get_total_duration(), 2.0 ** (semitones / 12.0))
    praat_call([manip, pt], "Replace pitch tier")
    res = praat_call(manip, "Get resynthesis (overlap-add)").values[0].astype(np.float32)
    return res


def brighten_vocal(audio: np.ndarray) -> np.ndarray:
    """Apply clean high-pass + bright presence boost + gentle soft-clipping."""
    if len(audio) < 64:
        return audio
    sos_hp = signal.butter(2, 110.0, btype="highpass", fs=SR, output="sos")
    y = signal.sosfilt(sos_hp, audio).astype(np.float32)
    # Presence boost around 3.4kHz
    b_p, a_p = signal.iirpeak(3400.0 / (SR / 2.0), Q=1.1)
    y = y + 0.25 * signal.lfilter(b_p, a_p, y).astype(np.float32)
    # Gentle warmth compression
    y = np.tanh(y * 1.15).astype(np.float32)
    return y


def add_light_reverb(stereo: np.ndarray, mix: float = 0.14) -> np.ndarray:
    """Add crisp bright studio room ambience."""
    delays_ms = [19, 31, 47, 67]
    decays = [0.32, 0.24, 0.17, 0.11]
    wet = np.zeros_like(stereo)
    for d_ms, dec in zip(delays_ms, decays):
        d = int(SR * d_ms / 1000.0)
        if d < len(stereo):
            wet[d:, 0] += stereo[:-d, 1] * dec
            wet[d:, 1] += stereo[:-d, 0] * dec
    return stereo * (1.0 - mix) + wet * mix


# ---------------------------------------------------------------------------
# Playful Kids SFX Generators
# ---------------------------------------------------------------------------
def sfx_stomp() -> np.ndarray:
    """Cute bouncy low stomp thud."""
    dur = 0.26
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    freq = 155.0 * np.exp(-t * 14.0) + 52.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    thud = np.sin(phase) * np.exp(-t * 11.0)
    # Wood tap transient
    rng = np.random.default_rng(42)
    tap = rng.normal(0, 1, len(t)).astype(np.float32) * np.exp(-t * 45.0)
    sos = signal.butter(2, [200, 1400], btype="bandpass", fs=SR, output="sos")
    tap = signal.sosfilt(sos, tap).astype(np.float32)
    y = (thud * 0.85 + tap * 0.45)
    return (y / max(1e-5, np.abs(y).max()) * 0.85).astype(np.float32)


def sfx_jump() -> np.ndarray:
    """Cheerful springy cartoon jump boing!"""
    dur = 0.34
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    freq = 280.0 + 620.0 * (1.0 - np.exp(-t * 7.5)) + 28.0 * np.sin(2.0 * np.pi * 24.0 * t)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = (np.maximum(0.0, np.sin(np.pi * np.clip(t / dur, 0, 1))) ** 0.7) * np.exp(-t * 2.5)
    y = (0.7 * np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)) * env
    return (y / max(1e-5, np.abs(y).max()) * 0.78).astype(np.float32)


def sfx_clap() -> np.ndarray:
    """Bright multi-hand energetic clap."""
    dur = 0.22
    n = int(SR * dur)
    rng = np.random.default_rng(101)
    y = np.zeros(n, dtype=np.float32)
    for offset_ms, amp in [(0, 0.9), (9, 0.75), (18, 0.65), (27, 0.45)]:
        s = int(SR * offset_ms / 1000.0)
        rem = n - s
        if rem <= 0:
            continue
        t = np.linspace(0, rem / SR, rem, dtype=np.float32)
        burst = rng.normal(0, 1, rem).astype(np.float32) * np.exp(-t * 36.0)
        y[s:] += burst * amp
    sos = signal.butter(2, [950, 4800], btype="bandpass", fs=SR, output="sos")
    y = signal.sosfilt(sos, y).astype(np.float32)
    return (y / max(1e-5, np.abs(y).max()) * 0.82).astype(np.float32)


def sfx_spin() -> np.ndarray:
    """Playful whoosh + sparkling ascending chime swirl."""
    dur = 0.55
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(77)
    noise = rng.normal(0, 1, n).astype(np.float32)
    sos = signal.butter(2, [600, 3200], btype="bandpass", fs=SR, output="sos")
    whoosh = signal.sosfilt(sos, noise).astype(np.float32) * (np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.3) * 0.5
    # Sparkling swirl notes (C6, D6, E6, G6, A6, C7)
    chime = np.zeros(n, dtype=np.float32)
    notes = [84, 86, 88, 91, 93, 96]
    for idx, mn in enumerate(notes):
        s = int(idx * 0.065 * SR)
        rem = n - s
        if rem <= 0:
            continue
        tt = np.linspace(0, rem / SR, rem, dtype=np.float32)
        f = midi_to_hz(mn)
        chime[s:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 10.0) * 0.35
    y = whoosh + chime
    return (y / max(1e-5, np.abs(y).max()) * 0.78).astype(np.float32)


def sfx_sparkle() -> np.ndarray:
    """Magic twinkling chime for surprises & transitions."""
    dur = 0.75
    n = int(SR * dur)
    y = np.zeros(n, dtype=np.float32)
    for idx, mn in enumerate([79, 84, 88, 91, 96, 100]):
        s = int(idx * 0.055 * SR)
        rem = n - s
        if rem <= 0:
            continue
        t = np.linspace(0, rem / SR, rem, dtype=np.float32)
        f = midi_to_hz(mn)
        y[s:] += (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 6.5)
    return (y / max(1e-5, np.abs(y).max()) * 0.72).astype(np.float32)


def sfx_pop() -> np.ndarray:
    """Cute bubble/balloon pop sound."""
    dur = 0.14
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    freq = 240.0 + 780.0 * (t / dur) ** 0.5
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    y = np.sin(phase) * np.exp(-t * 28.0)
    return (y / max(1e-5, np.abs(y).max()) * 0.75).astype(np.float32)


def sfx_fanfare() -> np.ndarray:
    """Bright celebratory mini-fanfare."""
    dur = 0.95
    n = int(SR * dur)
    y = np.zeros(n, dtype=np.float32)
    events = [(0.0, [72, 76, 79]), (0.16, [76, 79, 84]), (0.34, [79, 84, 88, 91])]
    for start_s, chord in events:
        s = int(start_s * SR)
        rem = n - s
        if rem <= 0:
            continue
        t = np.linspace(0, rem / SR, rem, dtype=np.float32)
        for mn in chord:
            f = midi_to_hz(mn)
            y[s:] += (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 4.5)
    return (y / max(1e-5, np.abs(y).max()) * 0.75).astype(np.float32)


# ---------------------------------------------------------------------------
# Real-Instrument BGM Generator via MIDI + FluidSynth
# ---------------------------------------------------------------------------
CHORD_VOICINGS = {
    "C":  [60, 64, 67, 72],
    "G":  [55, 59, 62, 67],
    "Am": [57, 60, 64, 69],
    "F":  [53, 57, 60, 65],
    "Dm": [50, 53, 57, 62],
    "D":  [62, 66, 69, 74],
    "A":  [57, 61, 64, 69],
    "Bm": [59, 62, 66, 71],
    "Em": [52, 55, 59, 64],
    "Bb": [58, 62, 65, 70],
}

BASS_ROOT = {
    "C": 48, "G": 43, "Am": 45, "F": 41, "Dm": 38,
    "D": 50, "A": 45, "Bm": 47, "Em": 40, "Bb": 46,
}


def render_bgm_midi(
    bpm: float,
    chord_bars: list,
    melody_notes: list = None,
    finale_start_bar: int = -1,
    style: str = "ukulele_pop",
) -> np.ndarray:
    """Render lively acoustic-instrument kids BGM (Ukulele/Guitar, Bright Piano, Marimba, Bass, Claps/Shaker)."""
    midi = MIDIFile(7, deinterleave=False)
    for tr in range(7):
        midi.addTempo(tr, 0, bpm)

    # Track 0 (Ch 0): Nylon Guitar / Ukulele strum
    midi.addProgramChange(0, 0, 0, 24)  # Acoustic Guitar (nylon)
    # Track 1 (Ch 1): Bright Acoustic Piano
    midi.addProgramChange(1, 1, 0, 1)
    # Track 2 (Ch 2): Marimba / Xylophone sparkle
    midi.addProgramChange(2, 2, 0, 12)
    # Track 3 (Ch 3): Acoustic Bass
    midi.addProgramChange(3, 3, 0, 32)
    # Track 4 (Ch 4): Glockenspiel (for finale sparkle)
    midi.addProgramChange(4, 4, 0, 9)
    # Track 5 (Ch 9): Drums & Hand Claps / Shaker
    # Track 6 (Ch 5): Dedicated Marimba melody support
    midi.addProgramChange(6, 5, 0, 12)

    for bar_idx, chord in enumerate(chord_bars):
        b0 = bar_idx * 4.0
        notes = CHORD_VOICINGS.get(chord, CHORD_VOICINGS["C"])
        root = BASS_ROOT.get(chord, 48)
        is_finale = (finale_start_bar >= 0 and bar_idx >= finale_start_bar)
        boost = 12 if is_finale else 0

        # Ukulele-like upbeat strum pattern (1, 2&, 3, 4&)
        strum_beats = [(0.0, 0.45, 86), (1.0, 0.35, 76), (1.5, 0.40, 82), (2.5, 0.40, 84), (3.0, 0.35, 74), (3.5, 0.40, 82)]
        if style == "march":
            strum_beats = [(0.0, 0.45, 88), (1.0, 0.45, 80), (2.0, 0.45, 88), (3.0, 0.45, 80)]
        for off, dur, vel in strum_beats:
            for ni, n in enumerate(notes):
                midi.addNote(0, 0, n + 12, b0 + off + ni * 0.015, dur, min(120, vel + boost))

        # Bright Piano bouncy chords on beats 1 & 3 (plus 2 & 4 in finale)
        piano_beats = [0.0, 2.0] if not is_finale else [0.0, 1.0, 2.0, 3.0]
        for pb in piano_beats:
            for n in notes[:3]:
                midi.addNote(1, 1, n, b0 + pb, 0.50, min(115, 72 + boost))

        # Marimba playful arpeggio
        arp = [notes[0] + 12, notes[1] + 12, notes[2] + 12, notes[1] + 12]
        for ai, an in enumerate(arp):
            midi.addNote(2, 2, an, b0 + ai * 1.0, 0.42, min(110, 68 + boost))

        # Acoustic Bass walking root - fifth
        midi.addNote(3, 3, root, b0 + 0.0, 0.80, min(115, 86 + boost))
        midi.addNote(3, 3, root + 7, b0 + 2.0, 0.80, min(110, 80 + boost))
        if is_finale:
            midi.addNote(3, 3, root + 5, b0 + 3.0, 0.65, 84)

        # Percussion (Channel 9): Kick(36), Hand Clap(39), Shaker/Maracas(70), Tambourine(54)
        midi.addNote(5, 9, 36, b0 + 0.0, 0.22, min(115, 88 + boost))
        midi.addNote(5, 9, 36, b0 + 2.0, 0.22, min(115, 84 + boost))
        midi.addNote(5, 9, 39, b0 + 1.0, 0.22, min(115, 78 + boost))
        midi.addNote(5, 9, 39, b0 + 3.0, 0.22, min(115, 82 + boost))
        for half in range(8):
            vel_sh = 56 if half % 2 == 0 else 42
            midi.addNote(5, 9, 70, b0 + half * 0.5, 0.18, min(100, vel_sh + boost // 2))
        if is_finale:
            midi.addNote(5, 9, 54, b0 + 1.0, 0.22, 86)
            midi.addNote(5, 9, 54, b0 + 3.0, 0.22, 86)
            if bar_idx == finale_start_bar:
                midi.addNote(5, 9, 49, b0, 1.4, 92)  # Crash cymbal!
            # Glockenspiel celebration sparkle
            midi.addNote(4, 4, notes[2] + 24, b0 + 0.0, 0.45, 84)
            midi.addNote(4, 4, notes[3] + 24, b0 + 2.0, 0.45, 88)

    # Optional melody reinforcement on dedicated Marimba track
    if melody_notes:
        for beat, dur, mn, vel in melody_notes:
            midi.addNote(6, 5, int(mn) + 12, float(beat), max(0.15, float(dur) * 0.78), int(vel))

    with tempfile.NamedTemporaryFile(suffix=".mid", delete=False) as mf:
        midi_path = mf.name
        midi.writeFile(mf)
    wav_path = midi_path.replace(".mid", ".wav")

    try:
        subprocess.run(
            [
                "fluidsynth", "-ni", "-q",
                "-r", str(SR),
                "-g", "1.1",
                "-F", wav_path,
                get_soundfont(),
                midi_path,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        audio, _ = sf.read(wav_path, dtype="float32")
        if audio.ndim == 1:
            audio = np.stack([audio, audio], axis=1)
        peak = np.abs(audio).max()
        if peak > 1e-5:
            audio = audio / peak * 0.72
        return audio
    finally:
        for p in (midi_path, wav_path):
            if os.path.exists(p):
                os.remove(p)


class AudioMixer:
    """Stereo timeline mixer for BGM + Singing Vocals + Dialogue + SFX."""
    def __init__(self, total_seconds: float):
        self.total_samples = int(math.ceil(total_seconds * SR))
        self.buf = np.zeros((self.total_samples, 2), dtype=np.float32)

    def add_stereo(self, audio: np.ndarray, start_sec: float, gain: float = 1.0):
        if audio.ndim == 1:
            audio = np.stack([audio, audio], axis=1)
        s = int(round(start_sec * SR))
        if s >= self.total_samples:
            return
        if s < 0:
            audio = audio[-s:]
            s = 0
        n = min(len(audio), self.total_samples - s)
        if n > 0:
            self.buf[s : s + n] += audio[:n] * gain

    def add_mono(self, audio: np.ndarray, start_sec: float, gain: float = 1.0, pan: float = 0.0):
        # pan: -1 (left) .. 0 (center) .. +1 (right)
        left_g = gain * math.cos((pan + 1.0) * math.pi / 4.0) * math.sqrt(2.0) / 1.4142
        right_g = gain * math.sin((pan + 1.0) * math.pi / 4.0) * math.sqrt(2.0) / 1.4142
        stereo = np.stack([audio * left_g, audio * right_g], axis=1)
        self.add_stereo(stereo, start_sec, gain=1.0)

    def save_wav(self, out_path: str):
        # Soft mastering limiter so audio is loud, bright, and zero-clipping
        y = add_light_reverb(self.buf, mix=0.10)
        peak = np.abs(y).max()
        if peak > 1e-5:
            y = y / peak * 0.96
        y = np.tanh(y * 1.08).astype(np.float32)
        y = np.clip(y, -0.98, 0.98)
        sf.write(out_path, y, SR, subtype="PCM_16")
        print(f"AUDIO SAVED: {out_path} ({len(y)/SR:.2f}s)")
