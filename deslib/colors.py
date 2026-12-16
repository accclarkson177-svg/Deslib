"""Colour helpers: pick a pleasant spine colour from a cover thumbnail."""

from __future__ import annotations

import colorsys
import hashlib

# Book-cloth colours used when a cover has no usable colour (white title pages).
CLOTH_PALETTE = (
    "#2f3f5f",  # navy
    "#7b2d32",  # burgundy
    "#2e5a4c",  # forest
    "#b4862f",  # mustard
    "#3d6a78",  # teal
    "#3b3a40",  # charcoal
    "#a4553a",  # terracotta
    "#5a3b5d",  # plum
    "#6a6a3c",  # olive
    "#cdbd9c",  # linen
    "#1f4c7a",  # cobalt
    "#8c6b4f",  # tan leather
)


def palette_color(seed: str) -> str:
    digest = hashlib.sha1(seed.encode("utf-8")).digest()
    return CLOTH_PALETTE[digest[0] % len(CLOTH_PALETTE)]


def dominant_color(samples: bytes, channels: int) -> tuple[int, int, int] | None:
    """Return the most prominent *saturated* colour of an RGB(A) buffer.

    Near-white, near-grey and near-black pixels are ignored; hue buckets are
    weighted by saturation so a small but vivid accent beats a large pale area.
    Returns ``None`` when the image is essentially colourless.
    """

    buckets: dict[int, list[float]] = {}
    total_pixels = 0
    dark_pixels = 0
    for i in range(0, len(samples) - channels + 1, channels):
        r, g, b = samples[i], samples[i + 1], samples[i + 2]
        total_pixels += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if v < 0.22:
            dark_pixels += 1
        if s < 0.18 or v < 0.15 or (v > 0.95 and s < 0.25):
            continue
        weight = (s ** 1.5) * (0.35 + v)
        bucket = int(h * 18) % 18
        acc = buckets.setdefault(bucket, [0.0, 0.0, 0.0, 0.0])
        acc[0] += weight
        acc[1] += r * weight
        acc[2] += g * weight
        acc[3] += b * weight

    if total_pixels == 0:
        return None
    if buckets:
        best = max(buckets.values(), key=lambda acc: acc[0])
        if best[0] / total_pixels > 0.012:
            return (round(best[1] / best[0]), round(best[2] / best[0]), round(best[3] / best[0]))
    if dark_pixels / total_pixels > 0.45:
        return (44, 44, 50)    # predominantly black cover
    return None


def spine_color(rgb: tuple[int, int, int] | None, seed: str) -> str:
    """Tame an extracted colour into a believable cloth/leather tone."""

    if rgb is None:
        return palette_color(seed)
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    l = min(max(l, 0.20), 0.52)
    s = min(s, 0.70)
    if s > 0.12:
        s = max(s, 0.30)
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def relative_luminance(hex_color: str) -> float:
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
