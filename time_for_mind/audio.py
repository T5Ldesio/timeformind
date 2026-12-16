"""Background music player with smooth, sample-accurate volume control.

Pipeline:  ffmpeg (decode, loop forever) -> numpy gain -> pacat (PulseAudio/PipeWire)

Doing the gain ourselves lets us fade in/out smoothly without needing
QtMultimedia or GStreamer Python bindings.
"""

from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import numpy as np

RATE = 48000
CHANNELS = 2
CHUNK_FRAMES = RATE // 20               # 50 ms per chunk
CHUNK_BYTES = CHUNK_FRAMES * CHANNELS * 2


class MusicPlayer:
    def __init__(self) -> None:
        self._ffmpeg: subprocess.Popen | None = None
        self._pacat: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._running = threading.Event()   # cleared == paused
        self._gain = 0.0                    # target gain set from the UI thread
        self._applied = 0.0                 # gain at end of the last chunk

    # -- public API ----------------------------------------------------
    @property
    def active(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, path: Path, gain: float = 0.0) -> None:
        self.stop()
        self._stop.clear()
        self._running.set()
        self._gain = self._applied = max(0.0, min(1.0, gain))
        self._ffmpeg = subprocess.Popen(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-stream_loop", "-1",
             "-i", str(path), "-f", "s16le", "-ac", str(CHANNELS),
             "-ar", str(RATE), "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        self._pacat = subprocess.Popen(
            ["pacat", "--playback", "--raw", "--format=s16le",
             f"--rate={RATE}", f"--channels={CHANNELS}", "--latency-msec=150",
             "--client-name=Time for mind", "--stream-name=Meditation"],
            stdin=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        self._thread = threading.Thread(target=self._pump, daemon=True)
        self._thread.start()

    def set_gain(self, gain: float) -> None:
        self._gain = max(0.0, min(1.0, gain))

    def pause(self) -> None:
        self._running.clear()

    def resume(self) -> None:
        self._running.set()

    def stop(self) -> None:
        self._stop.set()
        self._running.set()  # unblock a paused pump
        for p in (self._ffmpeg, self._pacat):
            if p and p.poll() is None:
                p.kill()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=1)
        for p in (self._ffmpeg, self._pacat):
            if p:
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
        self._ffmpeg = self._pacat = self._thread = None

    # -- worker --------------------------------------------------------
    def _pump(self) -> None:
        src, dst = self._ffmpeg.stdout, self._pacat.stdin
        try:
            while not self._stop.is_set():
                self._running.wait()
                if self._stop.is_set():
                    break
                buf = src.read(CHUNK_BYTES)
                if not buf:
                    break
                samples = np.frombuffer(buf, dtype=np.int16).reshape(-1, CHANNELS)
                target = self._gain
                # linear ramp across the chunk -> no zipper noise
                ramp = np.linspace(self._applied, target, len(samples),
                                   dtype=np.float32)[:, None]
                out = (samples.astype(np.float32) * ramp).astype(np.int16)
                self._applied = target
                dst.write(out.tobytes())
        except (BrokenPipeError, ValueError, OSError):
            pass
        finally:
            try:
                dst.close()
            except OSError:
                pass
