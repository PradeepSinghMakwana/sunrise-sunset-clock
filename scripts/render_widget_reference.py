#!/usr/bin/env python3
"""Render a deterministic reference video for the existing sunrise/sunset widget contract.

This is an independent reference renderer, not an Android screen recording.
The default coordinates are an explicit synthetic fixture (0°, 0°, UTC), not
the user's location. Logical time advances 60x faster than playback time.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION_SECONDS = 12
TIME_SCALE = 60
BACKGROUND = (12, 19, 31)
CARD = (25, 36, 53)
WHITE = (248, 250, 255)
MUTED = (166, 183, 204)
SUNRISE = (255, 210, 122)
SUNSET = (255, 178, 138)
ACCENT = (104, 174, 255)


def solar_event_utc(day: date, latitude: float, longitude: float, sunrise: bool) -> float:
    """NOAA-style sunrise/sunset approximation; returns UTC decimal hours."""
    n = day.timetuple().tm_yday
    longitude_hour = longitude / 15.0
    t = n + ((6.0 if sunrise else 18.0) - longitude_hour) / 24.0
    mean_anomaly = 0.9856 * t - 3.289
    true_longitude = (mean_anomaly + 1.916 * math.sin(math.radians(mean_anomaly))
                      + 0.020 * math.sin(2 * math.radians(mean_anomaly)) + 282.634) % 360
    right_ascension = math.degrees(math.atan(0.91764 * math.tan(math.radians(true_longitude)))) % 360
    right_ascension += (math.floor(true_longitude / 90) * 90
                        - math.floor(right_ascension / 90) * 90)
    right_ascension /= 15.0
    sin_declination = 0.39782 * math.sin(math.radians(true_longitude))
    cos_declination = math.cos(math.asin(sin_declination))
    denominator = cos_declination * math.cos(math.radians(latitude))
    if abs(denominator) < 1e-12:
        raise ValueError("Sunrise/sunset is undefined for this fixture")
    cos_hour_angle = ((math.cos(math.radians(90.833))
                       - sin_declination * math.sin(math.radians(latitude))) / denominator)
    if not -1 <= cos_hour_angle <= 1:
        raise ValueError("No sunrise/sunset for this date and coordinate fixture")
    hour_angle = (360 - math.degrees(math.acos(cos_hour_angle)) if sunrise
                  else math.degrees(math.acos(cos_hour_angle))) / 15.0
    local_mean_time = hour_angle + right_ascension - 0.06571 * t - 6.622
    return (local_mean_time - longitude_hour) % 24.0


def clock_text(seconds: int) -> str:
    value = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)
    return value.strftime("%I:%M:%S %p")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    candidates = [
        Path("/usr/share/fonts/truetype/dejavu") / name,
        Path("/usr/share/fonts/dejavu") / name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.truetype(name, size)


def draw_frame(frame_index: int, day: date, sunrise: str, sunset: str,
               latitude: float, longitude: float, output: Path) -> dict:
    playback_seconds = frame_index / FPS
    virtual_seconds = int(round(playback_seconds * TIME_SCALE))
    current = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc) + timedelta(
        hours=6, seconds=virtual_seconds
    )

    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    # Header and deterministic-time explanation.
    draw.text((76, 54), "SUNRISE / SUNSET CLOCK", font=font(24, True), fill=ACCENT)
    draw.text((76, 94), "DETERMINISTIC REFERENCE RENDER", font=font(16, True), fill=MUTED)
    draw.text((76, 132), "12-second playback  ·  12-minute virtual clock sequence",
              font=font(18), fill=MUTED)

    # Widget card: proportions and typography mirror the existing XML contract.
    card = (250, 205, 1030, 625)
    draw.rounded_rectangle(card, radius=28, fill=CARD)
    date_label = current.strftime("%A, %B %d, %Y").upper()
    draw.text((310, 248), date_label, font=font(20, True), fill=(216, 229, 245))
    draw.text((310, 300), current.strftime("%I:%M:%S %p"),
              font=font(82, True), fill=WHITE)
    draw.rounded_rectangle((310, 424, 970, 426), radius=1, fill=(68, 85, 107))
    draw.text((340, 468), "SUNRISE", font=font(19, True), fill=SUNRISE)
    draw.text((340, 515), sunrise, font=font(34, True), fill=WHITE)
    draw.text((700, 468), "SUNSET", font=font(19, True), fill=SUNSET)
    draw.text((700, 515), sunset, font=font(34, True), fill=WHITE)

    # Fixture disclosure: values are reproducible and not presented as user's location.
    footer = f"FIXTURE: {latitude:.2f}°, {longitude:.2f}°  ·  UTC  ·  DATE: {day.isoformat()}"
    draw.text((76, 660), footer, font=font(16), fill=MUTED)
    draw.text((965, 660), f"FRAME {frame_index + 1:03d}/{FPS * DURATION_SECONDS}",
              font=font(14, True), fill=MUTED)

    path = output / f"frame_{frame_index:05d}.png"
    image.save(path, optimize=True)
    return {
        "frame": frame_index,
        "playback_timestamp_ns": round(frame_index * 1_000_000_000 / FPS),
        "virtual_elapsed_ns": virtual_seconds * 1_000_000_000,
        "clock": current.strftime("%I:%M:%S %p"),
        "date": current.strftime("%Y-%m-%d"),
        "image": path.name,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("visual-evidence"))
    parser.add_argument("--date", type=date.fromisoformat, default=date(2026, 12, 5))
    parser.add_argument("--latitude", type=float, default=0.0)
    parser.add_argument("--longitude", type=float, default=0.0)
    args = parser.parse_args()
    if not -90 <= args.latitude <= 90 or not -180 <= args.longitude <= 180:
        raise SystemExit("Latitude/longitude outside valid bounds")
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is required to encode the MP4")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    sunrise_hour = solar_event_utc(args.date, args.latitude, args.longitude, True)
    sunset_hour = solar_event_utc(args.date, args.latitude, args.longitude, False)
    sunrise = (datetime.min + timedelta(hours=sunrise_hour)).strftime("%I:%M %p")
    sunset = (datetime.min + timedelta(hours=sunset_hour)).strftime("%I:%M %p")

    records = [
        draw_frame(i, args.date, sunrise, sunset, args.latitude, args.longitude, args.output_dir)
        for i in range(FPS * DURATION_SECONDS)
    ]
    report = {
        "artifact_type": "independent-reference-render",
        "not_android_capture": True,
        "date": args.date.isoformat(),
        "fixture": {"latitude": args.latitude, "longitude": args.longitude,
                    "timezone": "UTC", "synthetic": True},
        "solar_method": "NOAA-style sunrise/sunset approximation (90.833-degree zenith)",
        "sunrise_utc": sunrise,
        "sunset_utc": sunset,
        "fps": FPS,
        "duration_seconds": DURATION_SECONDS,
        "virtual_time_scale": TIME_SCALE,
        "frame_count": len(records),
        "frames": records,
    }
    (args.output_dir / "frame-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "preview.png").write_bytes(
        (args.output_dir / "frame_00000.png").read_bytes()
    )
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(FPS), "-i", str(args.output_dir / "frame_%05d.png"),
        "-frames:v", str(len(records)), "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(args.output_dir / "widget-reference.mp4"),
    ], check=True)
    print(json.dumps({
        "video": str(args.output_dir / "widget-reference.mp4"),
        "frames": len(records), "fps": FPS, "duration_seconds": DURATION_SECONDS,
        "sunrise_utc": sunrise, "sunset_utc": sunset,
    }, indent=2))


if __name__ == "__main__":
    main()
