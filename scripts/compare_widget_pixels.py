#!/usr/bin/env python3
"""Exact, full-resolution RGBA pixel comparison for Android screenshot evidence.

No resizing, alignment, blur, antialiasing tolerance, or perceptual threshold is
applied. A single differing channel in a single pixel is a failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from PIL import Image, ImageChops


def compare(reference: Path, actual: Path, diff_path: Path) -> dict:
    with Image.open(reference) as ref_image, Image.open(actual) as actual_image:
        ref = ref_image.convert("RGBA")
        got = actual_image.convert("RGBA")
        if ref.size != got.size:
            return {
                "reference": str(reference), "actual": str(actual),
                "passed": False, "reason": "dimension_mismatch",
                "reference_size": list(ref.size), "actual_size": list(got.size),
                "differing_pixels": None, "total_pixels": ref.width * ref.height,
            }
        diff = ImageChops.difference(ref, got)
        pixels = list(diff.getdata())
        differing = sum(1 for pixel in pixels if any(channel != 0 for channel in pixel))
        max_channel_error = max((channel for pixel in pixels for channel in pixel), default=0)
        diff_path.parent.mkdir(parents=True, exist_ok=True)
        # Preserve a lossless diagnostic: black means exact; non-black marks a
        # pixel with one or more unequal RGBA channels.
        diff.save(diff_path, format="PNG")
        total = ref.width * ref.height
        return {
            "reference": str(reference), "actual": str(actual),
            "passed": differing == 0, "reason": None if differing == 0 else "pixel_mismatch",
            "width": ref.width, "height": ref.height,
            "differing_pixels": differing, "total_pixels": total,
            "mismatch_ratio": differing / total if total else 0.0,
            "max_channel_error": max_channel_error,
            "diff_image": str(diff_path),
            "comparison": "exact RGBA equality; zero tolerance",
        }


def compare_directories(reference_dir: Path, actual_dir: Path, output_dir: Path) -> dict:
    references = {p.name: p for p in reference_dir.glob("*.png")}
    actuals = {p.name: p for p in actual_dir.glob("*.png")}
    names = sorted(set(references) | set(actuals))
    results = []
    for name in names:
        if name not in references or name not in actuals:
            results.append({
                "name": name, "passed": False,
                "reason": "missing_reference" if name not in references else "missing_actual",
            })
            continue
        results.append({"name": name, **compare(
            references[name], actuals[name], output_dir / f"{Path(name).stem}-diff.png"
        )})
    return {
        "passed": bool(results) and all(item["passed"] for item in results),
        "mode": "exact full-frame RGBA comparison",
        "reference_dir": str(reference_dir), "actual_dir": str(actual_dir),
        "images_compared": sum(1 for item in results if "differing_pixels" in item),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-dir", type=Path, required=True)
    parser.add_argument("--actual-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("pixel-comparison-report.json"))
    args = parser.parse_args()
    if not args.reference_dir.is_dir() or not args.actual_dir.is_dir():
        parser.error("reference and actual directories must both exist")
    report = compare_directories(args.reference_dir, args.actual_dir, args.output_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
