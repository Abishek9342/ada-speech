import numpy as np
import pytest

from ada.stt.augment import SR, add_noise, augment, degrade, telephone


def _tone(freq, seconds=1.0):
    t = np.arange(int(SR * seconds)) / SR
    return (0.3 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _band_energy(x, lo, hi):
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return spec[(f >= lo) & (f < hi)].sum()


def test_telephone_keeps_voice_band_and_cuts_highs():
    x = _tone(1000) + _tone(6000)
    y = telephone(x)
    assert y.shape == x.shape and y.dtype == np.float32 and np.isfinite(y).all()
    assert _band_energy(y, 5500, 6500) < 0.01 * _band_energy(y, 900, 1100)


def test_noise_hits_target_snr():
    x = _tone(500, 2.0)
    y = add_noise(x, 10.0, np.random.default_rng(0))
    snr = 10 * np.log10(np.mean(x**2) / np.mean((y - x) ** 2))
    assert snr == pytest.approx(10.0, abs=0.5)


def test_degrade_is_deterministic_and_augment_is_safe():
    x = _tone(800)
    assert np.array_equal(degrade(x, "noise10", seed=3), degrade(x, "noise10", seed=3))
    y = augment(x, np.random.default_rng(1), p_telephone=1.0, p_noise=1.0)
    assert y.shape == x.shape and np.abs(y).max() <= 1.0
    assert augment(np.zeros(0, np.float32), np.random.default_rng(1)).size == 0
    with pytest.raises(ValueError):
        degrade(x, "underwater")
