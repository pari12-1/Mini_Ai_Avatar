from threading import Lock
from typing import BinaryIO

import av
from faster_whisper import WhisperModel
import numpy as np


SAMPLE_RATE = 16000
model = None
model_lock = Lock()


def speech_to_text(audio: BinaryIO) -> str:
    global model

    resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
    samples = []
    with av.open(audio, mode="r") as media:
        if not media.streams.audio:
            raise ValueError("No audio track was found.")
        for frame in media.decode(audio=0):
            frame.pts = None
            samples.extend(output.to_ndarray().ravel() for output in resampler.resample(frame))
        samples.extend(output.to_ndarray().ravel() for output in resampler.resample(None))

    if not samples:
        return ""
    waveform = np.concatenate(samples).astype(np.float32) / 32768.0

    with model_lock:
        if model is None:
            model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)

    segments, _ = model.transcribe(waveform, language="en", beam_size=1)
    return " ".join(segment.text.strip() for segment in segments)
