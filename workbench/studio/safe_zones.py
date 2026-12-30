"""Shared portrait safe-zone profiles. Coordinates describe important content."""
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parents[1] / "studio/safe-zones.json"
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
PROFILES = CONFIG["profiles"]


def safe_rect(platform="universal", width=1080, height=1920):
    if platform not in PROFILES:
        raise ValueError(f"未知平台：{platform}，可用值：{', '.join(PROFILES)}")
    base_w, base_h = CONFIG["canvas"]
    left, top, right, bottom = PROFILES[platform]["rect"]
    return (round(left * width / base_w), round(top * height / base_h),
            round(right * width / base_w), round(bottom * height / base_h))


def contains(rect, bounds):
    left, top, right, bottom = rect
    x1, y1, x2, y2 = bounds
    return left <= x1 <= x2 <= right and top <= y1 <= y2 <= bottom
