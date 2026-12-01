"""Hugging Face Space demo for ADA-STT Tamil (CPU). Upload this folder as a Gradio Space."""

import time

import gradio as gr
from faster_whisper import BatchedInferencePipeline, WhisperModel

MODEL_ID = "abishek-aiml/ada-stt-tamil-base"
model = BatchedInferencePipeline(model=WhisperModel(MODEL_ID, device="cpu", compute_type="int8"))


def transcribe(audio_path: str | None) -> str:
    if not audio_path:
        return "Record or upload some Tamil speech first."
    start = time.perf_counter()
    # VAD-cut chunks of at most 15 s: ADA is trained on single utterances, and 30 s windows drop sentences.
    segments, info = model.transcribe(audio_path, language="ta", beam_size=5, batch_size=4,
                                      chunk_length=15, without_timestamps=True)
    text = " ".join(s.text.strip() for s in segments).strip()
    took = time.perf_counter() - start
    return f"{text or '(no speech found)'}\n\n[{info.duration:.1f} s of audio in {took:.1f} s on CPU]"


demo = gr.Interface(
    fn=transcribe,
    inputs=gr.Audio(sources=["microphone", "upload"], type="filepath", label="Tamil speech"),
    outputs=gr.Textbox(label="Transcript", lines=6),
    title="ADA-STT Tamil v0.1",
    description="A 78 MB Tamil speech-to-text model that runs on a plain CPU. "
                "Numbers come out as Tamil words; no punctuation. "
                "Code: https://github.com/Abishek9342/ada-speech",
    flagging_mode="never",
)

if __name__ == "__main__":
    demo.launch()
