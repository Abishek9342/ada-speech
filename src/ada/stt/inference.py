"""CPU-first inference for ADA-STT.

Uses faster-whisper (CTranslate2) with int8 weights, which is typically
several times faster than plain PyTorch on a CPU and needs no GPU.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np

LONG_AUDIO_SECONDS = 15  # longer audio is VAD-chunked into pieces of at most this length


@dataclass
class Result:
    text: str
    language: str
    audio_seconds: float
    elapsed_seconds: float

    @property
    def real_time_factor(self) -> float:
        """< 1.0 means faster than real time."""
        return self.elapsed_seconds / self.audio_seconds if self.audio_seconds else float("inf")


class Transcriber:
    """Load once, transcribe many files.

    Args:
        model: a Hugging Face repo id or a local folder in CTranslate2 format
            (produced by scripts/stt/export_ct2.py). Stock Whisper sizes such as
            "tiny", "base" or "small" also work, which is handy as a baseline.
        device: "cpu" (default, what end users have) or "cuda".
        compute_type: "int8" is the right choice on CPU.
        cpu_threads: 0 lets CTranslate2 decide.
    """

    def __init__(
        self,
        model: str = "base",
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int = 0,
    ) -> None:
        from faster_whisper import WhisperModel

        self._model = WhisperModel(
            model, device=device, compute_type=compute_type, cpu_threads=cpu_threads
        )
        self._pipeline = None

    def _batched(self):
        if self._pipeline is None:
            from faster_whisper import BatchedInferencePipeline

            self._pipeline = BatchedInferencePipeline(model=self._model)
        return self._pipeline

    def transcribe(
        self,
        audio_path: str | np.ndarray,
        language: str | None = None,
        beam_size: int = 5,
        vad_filter: bool = True,
        without_timestamps: bool = True,
    ) -> Result:
        """Transcribe one audio file.

        vad_filter=True skips silence before decoding. It is on by default because
        Whisper-style models tend to invent text during long silences.

        without_timestamps=True matches how ADA (and most community fine-tunes) are
        trained. With timestamps on, fine-tuned models sometimes emit the whole
        transcript twice: on FLEURS Tamil this took vasista22/whisper-tamil-small
        from 157% to 76% WER on the affected clips.
        """
        from faster_whisper import decode_audio

        start = time.perf_counter()
        # A file path, or an already-decoded 16 kHz float32 array (used by evaluate.py --degrade).
        audio = (decode_audio(audio_path, sampling_rate=16_000) if isinstance(audio_path, str)
                 else audio_path)
        if vad_filter and len(audio) > LONG_AUDIO_SECONDS * 16_000:
            # Long audio: ADA is trained on single utterances (mostly under 15 s), and decoding a full
            # 30 s window drops whole sentences (1-minute test: CER 40-50%). VAD-cut chunks of at most
            # 15 s, decoded independently, bring it back to the short-clip level (CER ~4%).
            segments, info = self._batched().transcribe(
                audio, language=language, beam_size=beam_size, batch_size=4,
                chunk_length=LONG_AUDIO_SECONDS, without_timestamps=True,
            )
        else:
            segments, info = self._model.transcribe(
                audio,
                language=language,
                beam_size=beam_size,
                vad_filter=vad_filter,
                condition_on_previous_text=False,  # reduces repetition loops
                without_timestamps=without_timestamps,
            )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return Result(
            text=text,
            language=info.language,
            audio_seconds=info.duration,
            elapsed_seconds=time.perf_counter() - start,
        )
