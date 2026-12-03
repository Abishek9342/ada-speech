"""Non-Whisper baselines, scored through the same evaluate.py loop (same clips, normalisation, CI, paired tests).

AI4Bharat IndicConformer-600M-multilingual (MIT, gated on Hugging Face; loads AI4Bharat's own ONNX
wrapper code via trust_remote_code). Runs in its own venv (`.venv-indic`: torch CPU + torchaudio +
onnxruntime) so the training venv is untouched. It has no voice-activity filter; `vad_filter` is ignored.
"""

from __future__ import annotations

import time

from ada.stt.inference import Result

SR = 16_000


class IndicConformer:
    def __init__(self, name: str = "indicconformer", **_: object) -> None:
        import torch
        from transformers import AutoModel

        # "indicconformer" = RNNT decoding (AI4Bharat's better mode); "indicconformer:ctc" = CTC.
        self.decoding = name.split(":", 1)[1] if ":" in name else "rnnt"
        self._torch = torch
        self._model = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual",
                                                trust_remote_code=True)

    def transcribe(self, audio_path, language: str | None = None, beam_size: int = 5,
                   vad_filter: bool = True, without_timestamps: bool = True) -> Result:
        from faster_whisper import decode_audio

        start = time.perf_counter()
        audio = (decode_audio(audio_path, sampling_rate=SR) if isinstance(audio_path, str)
                 else audio_path)
        wav = self._torch.from_numpy(audio).float().unsqueeze(0)
        with self._torch.inference_mode():
            text = self._model(wav, language or "ta", self.decoding)
        if isinstance(text, (list, tuple)):
            text = " ".join(map(str, text))
        return Result(text=str(text).strip(), language=language or "ta",
                      audio_seconds=len(audio) / SR, elapsed_seconds=time.perf_counter() - start)


def load_model(name: str, device: str, compute_type: str):
    """evaluate.py model factory: IndicConformer names, else the faster-whisper Transcriber."""
    if name.startswith("indicconformer"):
        return IndicConformer(name)
    from ada.stt.inference import Transcriber

    return Transcriber(name, device=device, compute_type=compute_type)
