# Pixel-exact imitation and verification

The imitation is not accepted because it merely looks similar. Every corresponding
reference and imitation PNG must have identical dimensions and identical RGBA values
at every pixel. A one-channel difference in one pixel fails the comparison.

## Contract

- No resizing, crop alignment, blur, perceptual hash, antialiasing tolerance, or
  color-distance threshold.
- Compare full frames, not sampled pixels or every fourth pixel.
- Report total pixels, differing pixels, mismatch ratio, maximum channel error,
  and a lossless per-pixel difference image.
- Missing frames and dimension mismatches fail.
- Keep the actual Android screenshot/video as evidence. Do not silently use a
  generated mock as the reference oracle.

## Running the comparator

```sh
python -m pip install Pillow
python scripts/compare_widget_pixels.py \
  --reference-dir visual-reference \
  --actual-dir visual-imitation \
  --output-dir visual-diffs \
  --report visual-diffs/report.json
```

Exit status is nonzero if any frame differs by even one channel value.

## Reference integrity and limits

A trusted reference set must be captured from the intended Android API level,
launcher build, display size/density, font scale, locale, timezone, app build,
widget state, and controlled clock. Store its environment manifest alongside
the PNGs. Pixel equality is meaningful only when those conditions match. A
baseline copied from the candidate imitation, or created automatically from
the same run being tested, is circular and is not an acceptable oracle.

Dynamic content such as seconds, date, status/navigation bars, launcher clock,
and animation state must be fixed or explicitly synchronized before capture.
Do not mask those regions: either control them or document a separately justified
comparison scope. The default comparator checks the complete image.

## Current status

The comparator and its unit tests establish the exact comparison mechanism.
A trusted golden screenshot sequence still needs to be captured and reviewed
from the Android 13 launcher flow before the imitation can claim pixel-perfect
verification. The previous synthetic 1280x720 reference renderer is not a
golden baseline for 1080x2400 Android launcher screenshots.
