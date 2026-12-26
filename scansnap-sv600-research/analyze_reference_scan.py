from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def high_pass(channel: np.ndarray) -> np.ndarray:
    padded = np.pad(channel, 1, mode="edge")
    smooth = sum(
        padded[1 + dy : 1 + dy + channel.shape[0], 1 + dx : 1 + dx + channel.shape[1]]
        for dy in (-1, 0, 1)
        for dx in (-1, 0, 1)
    ) / 9.0
    return channel - smooth


def overlap(a: np.ndarray, b: np.ndarray, dx: int, dy: int) -> tuple[np.ndarray, np.ndarray]:
    x0a = max(0, dx)
    x1a = min(a.shape[1], a.shape[1] + dx)
    y0a = max(0, dy)
    y1a = min(a.shape[0], a.shape[0] + dy)
    x0b = max(0, -dx)
    x1b = min(b.shape[1], b.shape[1] - dx)
    y0b = max(0, -dy)
    y1b = min(b.shape[0], b.shape[0] - dy)
    return a[y0a:y1a, x0a:x1a], b[y0b:y1b, x0b:x1b]


def correlation(a: np.ndarray, b: np.ndarray) -> float:
    a = a.ravel()
    b = b.ravel()
    a = a - a.mean()
    b = b - b.mean()
    denom = float(np.sqrt(np.dot(a, a) * np.dot(b, b)))
    return float(np.dot(a, b) / denom) if denom else 0.0


def best_integer_shift(reference: np.ndarray, target: np.ndarray, radius: int = 3) -> tuple[int, int, float, float]:
    scores: dict[tuple[int, int], float] = {}
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            a, b = overlap(reference, target, dx, dy)
            scores[(dx, dy)] = correlation(a, b)
    best = max(scores, key=scores.get)
    return best[0], best[1], scores[best], scores[(0, 0)]


def sharpness_proxy(gray: np.ndarray) -> tuple[float, float, int]:
    gx = np.abs(gray[:, 2:] - gray[:, :-2]) * 0.5
    gy = np.abs(gray[2:, :] - gray[:-2, :]) * 0.5
    gx = gx[1:-1, :]
    gy = gy[:, 1:-1]
    magnitude = np.hypot(gx, gy)
    edge = magnitude[magnitude > 8.0]
    if edge.size == 0:
        return 0.0, 0.0, 0
    return float(np.median(edge)), float(np.percentile(edge, 90)), int(edge.size)


def analyze_region(rgb: np.ndarray, name: str, y0: int, y1: int, x0: int, x1: int) -> None:
    region = rgb[y0:y1, x0:x1].astype(np.float32)
    hp = [high_pass(region[:, :, i]) for i in range(3)]
    gray = region @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    med, p90, count = sharpness_proxy(gray)
    rdx, rdy, rbest, rzero = best_integer_shift(hp[1], hp[0])
    bdx, bdy, bbest, bzero = best_integer_shift(hp[1], hp[2])
    fringe = np.max(np.stack(hp, axis=2), axis=2) - np.min(np.stack(hp, axis=2), axis=2)
    edge_mask = np.abs(high_pass(gray)) > 3.0
    fringe_p95 = float(np.percentile(fringe[edge_mask], 95)) if np.any(edge_mask) else 0.0
    print(
        f"{name}: roi=({x0},{y0})-({x1},{y1}); "
        f"R_to_G_shift=({rdx:+d},{rdy:+d}) ncc={rbest:.6f} zero={rzero:.6f}; "
        f"B_to_G_shift=({bdx:+d},{bdy:+d}) ncc={bbest:.6f} zero={bzero:.6f}; "
        f"edge_median={med:.3f} edge_p90={p90:.3f} edge_pixels={count}; "
        f"fringe_hp_p95={fringe_p95:.3f}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    with Image.open(args.image) as image:
        rgb = np.asarray(image.convert("RGB"))
        print(f"image={args.image}")
        print(f"size={image.width}x{image.height}; dpi={image.info.get('dpi')}")

    height, width = rgb.shape[:2]
    x0, x1 = int(width * 0.08), int(width * 0.92)
    analyze_region(rgb, "near_scanner/top", int(height * 0.06), int(height * 0.31), x0, x1)
    analyze_region(rgb, "middle", int(height * 0.35), int(height * 0.65), x0, x1)
    analyze_region(rgb, "far_from_scanner/bottom", int(height * 0.69), int(height * 0.94), x0, x1)


if __name__ == "__main__":
    main()
