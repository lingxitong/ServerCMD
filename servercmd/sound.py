"""界面声音反馈（可关闭）。

优先用 WAV + winsound.PlaySound 走默认音频设备；
Beep 在部分机器上会被静音或根本听不到。
"""

from __future__ import annotations

import math
import queue
import random
import struct
import threading
import wave
from io import BytesIO

# event -> 若干预设 (freq_hz, ms) 序列
_PRESETS: dict[str, list[list[tuple[int, int]]]] = {
    "cd": [
        [(523, 90), (659, 110)],
        [(440, 80), (554, 90), (659, 80)],
        [(392, 85), (523, 100)],
    ],
    "clear": [
        [(784, 70), (659, 70), (523, 90)],
        [(880, 60), (660, 70), (440, 90)],
    ],
    "connect": [
        [(392, 80), (523, 80), (659, 120)],
        [(440, 70), (554, 70), (698, 110)],
    ],
    "transfer_ok": [
        [(523, 80), (659, 80), (784, 140)],
        [(587, 70), (740, 70), (880, 120)],
    ],
    "transfer_skip": [
        [(494, 90), (494, 90)],
        [(440, 80), (440, 100)],
    ],
    "transfer_resume": [
        [(349, 80), (440, 80), (523, 100)],
    ],
    "error": [
        [(220, 140), (160, 160)],
        [(200, 120), (140, 150)],
    ],
    "ui": [
        [(700, 70)],
        [(760, 65)],
        [(640, 75)],
    ],
    "tab": [
        [(800, 55)],
        [(860, 50)],
    ],
    "key": [
        [(560, 45)],
        [(600, 40)],
        [(520, 50)],
    ],
    "open_xfer": [
        [(523, 70), (659, 70), (784, 70), (1046, 100)],
    ],
    "test": [
        [(523, 100), (659, 100), (784, 140)],
    ],
}

_SAMPLE_RATE = 22050
_VOLUME = 0.35


def _tone_pcm(freq: int, ms: int) -> bytes:
    n = max(1, int(_SAMPLE_RATE * ms / 1000))
    # 短淡入淡出，避免爆音
    attack = min(200, n // 8)
    release = min(300, n // 6)
    out = bytearray()
    for i in range(n):
        env = 1.0
        if i < attack:
            env = i / attack
        elif i > n - release:
            env = max(0.0, (n - i) / release)
        sample = int(32767 * _VOLUME * env * math.sin(2 * math.pi * freq * i / _SAMPLE_RATE))
        out += struct.pack("<h", max(-32767, min(32767, sample)))
    return bytes(out)


def _notes_to_wav(notes: list[tuple[int, int]]) -> bytes:
    pcm = bytearray()
    gap = _tone_pcm(0, 12)  # 静音间隔（freq=0 → 全 0）
    # freq=0 时 sin 为 0，可用；更干净直接补零
    gap = b"\x00\x00" * int(_SAMPLE_RATE * 0.012)
    for i, (freq, dur) in enumerate(notes):
        if freq <= 0:
            pcm += b"\x00\x00" * max(1, int(_SAMPLE_RATE * dur / 1000))
        else:
            pcm += _tone_pcm(freq, dur)
        if i + 1 < len(notes):
            pcm += gap
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(_SAMPLE_RATE)
        wf.writeframes(bytes(pcm))
    return buf.getvalue()


class SoundEngine:
    def __init__(self):
        self.enabled = True
        self._winsound = None
        try:
            import winsound as ws

            self._winsound = ws
        except Exception:
            self._winsound = None
        self._q: queue.Queue[list[tuple[int, int]] | None] = queue.Queue(maxsize=48)
        self._worker = threading.Thread(target=self._run, name="sound-worker", daemon=True)
        self._worker.start()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)

    def play(self, event: str) -> None:
        if not self.enabled or self._winsound is None:
            return
        presets = _PRESETS.get(event) or _PRESETS["ui"]
        notes = list(random.choice(presets))
        try:
            self._q.put_nowait(notes)
        except queue.Full:
            pass

    def _run(self) -> None:
        ws = self._winsound
        if ws is None:
            return
        while True:
            notes = self._q.get()
            if notes is None:
                break
            played = False
            try:
                wav = _notes_to_wav(notes)
                # SND_MEMORY：走默认播放设备，比 Beep 可靠
                ws.PlaySound(wav, ws.SND_MEMORY)
                played = True
            except Exception:
                played = False
            if not played:
                try:
                    for freq, dur in notes:
                        if freq > 0:
                            ws.Beep(max(37, min(int(freq), 32767)), max(20, int(dur)))
                    played = True
                except Exception:
                    played = False
            if not played:
                try:
                    ws.MessageBeep(ws.MB_OK)
                except Exception:
                    pass


_engine: SoundEngine | None = None


def get_sound_engine() -> SoundEngine:
    global _engine
    if _engine is None:
        _engine = SoundEngine()
    return _engine
