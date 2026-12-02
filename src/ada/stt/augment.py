"""Audio degradations for robustness: training-time augmentation and phone/noise test conditions.

The target use is call audio (CRM call summaries), which is 8 kHz narrowband, mu-law coded and often
noisy, while all training corpora are clean 16 kHz phone/laptop recordings. These functions take and
return 16 kHz float32 mono arrays, so the rest of the pipeline is unchanged.
"""

from __future__ import annotations

import numpy as np

SR = 16_000


def telephone(x: np.ndarray, rng: np.random.Generator | None = None) -> np.ndarray:
    """Narrowband phone line: 300-3400 Hz band, 8 kHz sampling, G.711 mu-law 8-bit coding."""
    from scipy.signal import butter, resample_poly, sosfilt

    y = resample_poly(x, 1, 2)  # 8 kHz (its anti-alias filter removes everything above 4 kHz)
    y = sosfilt(butter(4, [300, 3400], btype="bandpass", fs=8000, output="sos"), y)
    peak = np.max(np.abs(y)) or 1.0
    y = y / peak * 0.9
    mu = 255.0
    q = np.sign(y) * np.log1p(mu * np.abs(y)) / np.log1p(mu)  # mu-law compress
    q = np.round((q + 1) * 127.5) / 127.5 - 1  # 8-bit
    y = np.sign(q) * np.expm1(np.abs(q) * np.log1p(mu)) / mu  # expand
    y = resample_poly(y * peak / 0.9, 2, 1)[: len(x)]
    return y.astype(np.float32)


def _colored_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """White, pink or brown noise (random), unit RMS."""
    white = rng.standard_normal(n)
    kind = rng.integers(3)
    if kind == 0:
        noise = white
    else:
        spec = np.fft.rfft(white)
        f = np.arange(len(spec), dtype=np.float64)
        f[0] = 1.0
        spec /= f ** (0.5 if kind == 1 else 1.0)
        noise = np.fft.irfft(spec, n)
    return noise / (np.sqrt(np.mean(noise**2)) or 1.0)


def add_noise(x: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    """Add colored noise at the given signal-to-noise ratio (dB)."""
    rms = np.sqrt(np.mean(x.astype(np.float64) ** 2))
    if rms == 0:
        return x
    noise = _colored_noise(len(x), rng) * rms / (10 ** (snr_db / 20))
    return (x + noise).astype(np.float32)


def degrade(x: np.ndarray, condition: str, seed: int = 0) -> np.ndarray:
    """Fixed test conditions: 'telephone', 'noise10' (10 dB SNR), 'telephone_noise' (both)."""
    rng = np.random.default_rng(seed)
    if condition == "telephone":
        return telephone(x)
    if condition.startswith("noise"):
        return add_noise(x, float(condition[5:] or 10), rng)
    if condition == "telephone_noise":
        return telephone(add_noise(x, 15.0, rng))
    raise ValueError(f"unknown condition {condition!r}")


def augment(x: np.ndarray, rng: np.random.Generator, p_telephone: float = 0.3,
            p_noise: float = 0.3, snr_range: tuple[float, float] = (5.0, 30.0)) -> np.ndarray:
    """Random training augmentation: noise and/or phone line, plus a random gain."""
    if len(x) == 0:
        return x
    if rng.random() < p_noise:
        x = add_noise(x, float(rng.uniform(*snr_range)), rng)
    if rng.random() < p_telephone:
        x = telephone(x)
    x = x * float(10 ** (rng.uniform(-6, 6) / 20))
    return np.clip(x, -1.0, 1.0).astype(np.float32)
