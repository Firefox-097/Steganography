"""Spatial LSB statistics; used identically during training and inference."""
import numpy as np


def features(rgb):
    pixels = np.asarray(rgb, dtype=np.uint8).reshape(-1, 3)
    result = []
    # Fixed prefixes reflect sequential red-channel embedding. Comparing red
    # with the other two channels helps control for image content.
    for size in (1024, 4096, 16384, 65536):
        block = pixels[:min(size, len(pixels))]
        if len(block) < 64:
            result.extend([0.0] * (3 * 18 + 3))
            continue
        for channel in range(3):
            p = block[:, channel]
            hist = np.bincount(p, minlength=256).astype(np.float64)
            even, odd = hist[::2], hist[1::2]
            pair_sum = even + odd
            imbalance = (even - odd) / (pair_sum + 1.0)
            # Summary by luminance range, not raw semantic pixel histograms.
            for index in range(8):
                v = imbalance[index*16:(index+1)*16]
                w = pair_sum[index*16:(index+1)*16]
                result.append(float(np.sum(v*v*w) / (np.sum(w) + 1)))
                result.append(float(np.sum(v*w) / (np.sum(w) + 1)))
            bits = (p & 1).astype(np.float64)
            result.append(float(bits.mean()))
            result.append(float(np.mean(bits[1:] == bits[:-1])))
        bits = block & 1
        for a, b in ((0, 1), (0, 2), (1, 2)):
            result.append(float(np.mean(bits[:, a] == bits[:, b])))
    return np.asarray(result, dtype=np.float64)
