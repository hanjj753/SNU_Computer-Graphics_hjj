"""Linear radiance, display conversion, and render output."""

import json
from pathlib import Path

import numpy as np
from PIL import Image


def display_image(linear, exposure=2.4):
    mapped = np.maximum(linear, 0.0) * exposure
    mapped = mapped / (1.0 + mapped)
    srgb = np.where(mapped <= 0.0031308, mapped * 12.92,
                    1.055 * np.maximum(mapped, 0.0) ** (1.0 / 2.4) - 0.055)
    return Image.fromarray(np.uint8(np.clip(srgb * 255 + 0.5, 0, 255)))


def save_render(output, linear, stats, exposure, save_linear=False):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    display_image(linear, exposure).save(output)
    if save_linear:
        np.save(output.with_suffix(".npy"), linear.astype(np.float32))
    stats = {**stats, "exposure": exposure, "tone_mapping": "Reinhard, then exact sRGB transfer",
             "output": str(output.resolve())}
    output.with_suffix(".json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
