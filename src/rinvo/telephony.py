"""Convert 24 kHz model audio to the 8 kHz G.711 mu-law used on phone lines."""
import numpy as np

# Windowed-sinc low-pass at 3.6 kHz, so higher frequencies do not alias when downsampling.
_N = np.arange(-48, 49)
_TAPS = np.sinc(2 * 3600 / 24000 * _N) * np.hamming(len(_N))
_TAPS /= _TAPS.sum()


def to_mulaw8k(audio: np.ndarray) -> bytes:
    samples = np.nan_to_num(np.asarray(audio, dtype=np.float32))
    padded = np.pad(samples, len(_TAPS) // 2)
    low = np.convolve(padded, _TAPS, mode="valid")[::3]
    pcm = (np.clip(low, -1.0, 1.0) * 32767).astype(np.int32)
    sign = np.where(pcm < 0, 0x80, 0)
    magnitude = np.minimum(np.abs(pcm), 32635) + 0x84
    exponent = np.floor(np.log2(magnitude)).astype(np.int32) - 7
    mantissa = (magnitude >> (exponent + 3)) & 0x0F
    return (~(sign | (exponent << 4) | mantissa) & 0xFF).astype(np.uint8).tobytes()
