#!/usr/bin/env python3
"""
Генератор стандартных звуков для интервального таймера.
Все звуки синтезируются с нуля (в духе 8-битных игр), поэтому свободны от чужих прав.

Требуется: python3, numpy, ffmpeg (для кодирования в mp3).
Запуск:    python3 tools/generate_sounds.py
Результат: sounds/work.mp3, sounds/half.mp3, sounds/rest.mp3, sounds/finish.mp3
"""
import os
import subprocess
import wave

import numpy as np

SR = 44100
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds")


def note(freq, dur, kind="square", decay=6.0, attack=0.004, vibrato=0.0):
    """Одна нота с огибающей. kind: square | saw | tri | bell."""
    t = np.arange(int(SR * dur)) / SR
    f = freq * (1 + vibrato * np.sin(2 * np.pi * 6 * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    if kind == "square":
        w = np.sign(np.sin(phase)) * 0.6 + np.sin(phase) * 0.4
    elif kind == "saw":
        w = 2 * ((phase / (2 * np.pi)) % 1) - 1
    elif kind == "tri":
        w = 2 * np.abs(2 * ((phase / (2 * np.pi)) % 1) - 1) - 1
    elif kind == "bell":
        # FM-колокольчик: металлический тембр, заметно отличается от обычных писков
        mod = np.sin(phase * 3.5) * 2.2 * np.exp(-t * 5)
        w = np.sin(phase + mod)
    else:
        raise ValueError(kind)
    env = np.minimum(t / attack, 1.0) * np.exp(-decay * t)
    return w * env


def seq(parts, gap=0.0):
    """Склеивает ноты последовательно; parts = [(samples, start_offset_sec)]."""
    total = max(int(SR * off) + len(s) for s, off in parts)
    out = np.zeros(total)
    for s, off in parts:
        i = int(SR * off)
        out[i:i + len(s)] += s
    return out


def normalize(x, peak=0.9):
    return x / np.max(np.abs(x)) * peak


def fade_out(x, ms=15):
    n = int(SR * ms / 1000)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def equalize(x, target_rms=0.2):
    """Выравнивает громкость звуков между собой + мягкий лимитер от клиппинга."""
    rms = np.sqrt(np.mean(x ** 2))
    x = x * (target_rms / rms)
    return np.tanh(x * 1.2) / np.tanh(1.2) * 0.92


def save(name, x):
    x = fade_out(equalize(normalize(x)))
    os.makedirs(OUT_DIR, exist_ok=True)
    wav_path = os.path.join(OUT_DIR, name + ".wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    mp3_path = os.path.join(OUT_DIR, name + ".mp3")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path,
         "-codec:a", "libmp3lame", "-b:a", "128k", mp3_path],
        check=True,
    )
    os.remove(wav_path)
    print(f"{name}.mp3  {len(x) / SR:.2f} c")


# Ноты (Гц)
C5, E5, G5, A5 = 523.25, 659.25, 783.99, 880.00
C6, E6, G6 = 1046.50, 1318.51, 1567.98
C4, G4 = 261.63, 392.00

# 1) СТАРТ ТРЕНИРОВКИ — бодрый восходящий «ГО!» (три быстрые ноты вверх + акцент)
work = seq([
    (note(C5, 0.11, "square", decay=5), 0.00),
    (note(E5, 0.11, "square", decay=5), 0.11),
    (note(G5, 0.11, "square", decay=5), 0.22),
    (note(C6, 0.55, "square", decay=4), 0.33),
    (note(C6 / 2, 0.55, "saw", decay=4) * 0.5, 0.33),
])

# 2) СЕРЕДИНА (смена стороны) — звонкий двойной «дзинь-дзинь» колокольчиком
half = seq([
    (note(G6, 0.45, "bell", decay=7), 0.00),
    (note(G6, 0.45, "bell", decay=7), 0.22),
])

# 3) НАЧАЛО ОТДЫХА — мягкий нисходящий «выдох» (три ноты вниз, плавный тембр)
rest = seq([
    (note(G5, 0.35, "tri", decay=4.5), 0.00),
    (note(E5, 0.35, "tri", decay=4.5), 0.25),
    (note(C5, 0.80, "tri", decay=3.5), 0.50),
    (note(C4, 0.80, "tri", decay=3.5) * 0.5, 0.50),
])

# 4) КОНЕЦ ТРЕНИРОВКИ — короткая фанфара: арпеджио вверх и мажорный аккорд
finish = seq([
    (note(C5, 0.14, "square", decay=4), 0.00),
    (note(E5, 0.14, "square", decay=4), 0.14),
    (note(G5, 0.14, "square", decay=4), 0.28),
    (note(C6, 0.14, "square", decay=4), 0.42),
    (note(E6, 0.14, "square", decay=4), 0.56),
    (note(G6, 0.14, "square", decay=4), 0.70),
    # финальный аккорд
    (note(C6, 1.30, "square", decay=2.2) * 0.7, 0.84),
    (note(E6, 1.30, "square", decay=2.2) * 0.6, 0.84),
    (note(G6, 1.30, "square", decay=2.2) * 0.6, 0.84),
    (note(C5, 1.30, "saw", decay=2.2) * 0.4, 0.84),
])

if __name__ == "__main__":
    save("work", work)
    save("half", half)
    save("rest", rest)
    save("finish", finish)
