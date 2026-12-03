# ADA-STT Tamil v0.1: descriptions for each place it is published

## One line (GitHub "About", PyPI summary, Hugging Face card subtitle)

Fast, CPU-friendly Tamil speech-to-text: Whisper base fine-tuned on 354 h of open Tamil speech, 78 MB int8, about 7x faster than real time on 4 CPU threads.

## GitHub topics

`speech-recognition` `asr` `tamil` `whisper` `faster-whisper` `ctranslate2` `speech-to-text` `indian-languages` `cpu-inference` `open-source`

## Short description (Hugging Face model page intro, Space description)

ADA-STT Tamil v0.1 is a 74M-parameter Tamil speech recognition model that runs on an ordinary laptop CPU
with no GPU. It is OpenAI Whisper base fine-tuned on 354 hours of openly licensed Tamil speech from 766
speakers, plus English so it keeps English, and trained with simulated phone-line and noisy audio. On Tamil
test sets with unseen speakers it reaches a character error rate of 3-7%, about 3.5 times fewer errors than
stock Whisper small, while the int8 model is only 78 MB and uses about 256 MB of RAM. MIT licence; every
number is reproducible from the GitHub repo.

## Announcement (blog / social post draft; plain prose)

ADA-STT Tamil v0.1 is out. It is a small Tamil speech-to-text model that runs on a normal laptop CPU,
no GPU and no internet needed.

It started from OpenAI Whisper base, the 74M-parameter version, and was fine-tuned on about 354 hours
of open Tamil speech from Mozilla Common Voice, AI4Bharat Kathbath and the IISc-MILE corpus. The finished
model is 78 MB and transcribes about seven times faster than real time on four CPU threads.

On test sets of speakers it never heard during training, it gets 3 to 7 percent character error rate,
roughly a third of the errors of stock Whisper small. It was also trained on simulated phone-line and
noisy audio, so it holds up on lower-quality recordings.

I spent as much time on the testing as on the training: fixed test lists, confidence intervals, paired
comparisons between models, and checks that no test speaker or sentence leaked into training. The full
benchmark against Whisper large-v3 and other open Tamil models is in the repo.

Install it with `pip install ada-speech` and run `ada-stt recording.wav`. Code, model and evaluation are
MIT licensed. Feedback on real-world Tamil audio is very welcome.

Links: GitHub https://github.com/Abishek9342/ada-speech · Model https://huggingface.co/abishek-aiml/ada-stt-tamil-base
