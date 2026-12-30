"""Simulate portrait player cropping and controls for visual review.

These overlays are working approximations. Check the actual app before posting.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from safe_zones import CONFIG, PROFILES, safe_rect

FONT = Path("C:/Windows/Fonts/Noto Sans SC Medium (TrueType).otf")
W, H = 360, 800
UI = {
    "douyin": ("关注  ·  推荐", ("＋", "♡", "○", "☆", "↗"), "HyperFrames 帮你制作高质感片头", "合集  |  AI"),
    "xiaohongshu": ("返回      笔记", ("♡", "☆", "○", "↗"), "潮序的科技笔记", ""),
    "kuaishou": ("发现  ·  关注", ("＋", "♡", "○", "↗"), "HyperFrames 片头实测", ""),
    "wechat-channels": ("返回      视频号", ("♡", "☆", "○", "↗"), "科技拆解 · 片头实测", "合集  |  AI"),
    "bilibili": ("返回      播放", (), "潮序 · HyperFrames 实测", "弹幕  开启"),
    "tiktok": ("Following  ·  For You", ("＋", "♡", "○", "☆", "↗"), "HyperFrames intro study", ""),
    "reels": ("Reels", ("♡", "○", "↗", "☆"), "HyperFrames intro study", ""),
    "shorts": ("Shorts", ("♡", "○", "↗"), "HyperFrames intro study", ""),
    "universal": ("推荐", ("♡", "○", "☆", "↗"), "HyperFrames · 科技拆解", ""),
}


def font(size):
    return ImageFont.truetype(str(FONT), size)


def simulate_xiaohongshu(image, guides=False):
    """Approximate the full-screen note view shown in the supplied screenshot."""
    w, h = 360, 780
    im = image.convert("RGB").resize(tuple(CONFIG["canvas"]), Image.Resampling.LANCZOS)
    crop_width = round(im.height * 9 / 19.5)
    x = (im.width - crop_width) // 2
    im = im.crop((x, 0, x + crop_width, im.height)).resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
    layer = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(layer)
    for y in range(82):
        d.line((0, y, w, y), fill=(35, 38, 42, round(105 * (1 - y / 82) ** 1.4)))
    for y in range(585, h):
        d.line((0, y, w, y), fill=(26, 29, 32, min(245, round((y - 585) * 2.2))))
    d.text((28, 12), "9:41", font=font(16), fill="white")
    for i in range(4):
        d.rounded_rectangle((w - 63 + i * 5, 25 - i * 3, w - 60 + i * 5, 26), radius=1, fill="white")
    d.rounded_rectangle((w - 35, 15, w - 15, 25), radius=3, outline="white", width=2)
    # Back and search at the top. This player view has no right-side action rail.
    d.line([(24, 68), (16, 76), (24, 84)], fill="white", width=2)
    d.ellipse((w - 32, 68, w - 18, 82), outline="white", width=2)
    d.line((w - 20, 80, w - 14, 86), fill="white", width=2)
    d.ellipse((14, 610, 46, 642), fill="#0A2A43")
    d.text((30, 626), "TIDE", font=font(10), anchor="mm", fill="white")
    d.text((54, 626), "潮序", font=font(17), anchor="lm", fill="white")
    d.rounded_rectangle((96, 612, 145, 638), radius=13, fill="#F12542")
    d.text((121, 625), "关注", font=font(14), anchor="mm", fill="white")
    d.text((14, 657), "HyperFrames 帮你制作高质感片头尾", font=font(15), fill="white")
    d.rounded_rectangle((14, 676, 108, 699), radius=4, fill=(95, 99, 103, 225))
    d.text((21, 687), "合集 · AI 共3篇", font=font(12), anchor="lm", fill="white")
    d.rectangle((0, 710, w, h), fill=(12, 12, 14, 255))
    d.rounded_rectangle((14, 718, 143, 749), radius=15, fill="#262629")
    d.text((24, 733), "说点什么…", font=font(13), anchor="lm", fill="#A4A4A8")
    d.text((154, 733), "♡ 点赞   ☆ 收藏   ○ 评论", font=font(13), anchor="lm", fill="white")
    d.rounded_rectangle((w // 2 - 49, 766, w // 2 + 49, 770), radius=2, fill="white")
    im = Image.alpha_composite(im, layer).convert("RGB")
    if guides:
        l, top, r, b = safe_rect("xiaohongshu")
        ImageDraw.Draw(im).rectangle(((l - x) * w / crop_width, top * h / 1920,
                                      (r - x) * w / crop_width, b * h / 1920),
                                     outline="#22A66F", width=2)
    return im


def simulate(image, platform, guides=False):
    """Return a phone-sized approximation with a centered 9:20 cover crop."""
    if platform == "xiaohongshu":
        return simulate_xiaohongshu(image, guides)
    im = image.convert("RGB").resize(tuple(CONFIG["canvas"]), Image.Resampling.LANCZOS)
    crop_width = round(im.height * 9 / 20)
    x = (im.width - crop_width) // 2
    im = im.crop((x, 0, x + crop_width, im.height)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
    layer = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(layer)
    bottom = {"douyin": 630, "kuaishou": 625, "wechat-channels": 620,
              "xiaohongshu": 650, "bilibili": 675, "tiktok": 610,
              "reels": 605, "shorts": 620, "universal": 605}[platform]
    for y in range(100):
        d.line((0, y, W, y), fill=(35, 40, 47, round(115 * (1 - y / 100) ** 1.5)))
    for y in range(bottom - 35, H):
        alpha = min(235, round(170 * (y - bottom + 35) / 100))
        d.line((0, y, W, y), fill=(29, 34, 40, alpha))
    d.text((15, 10), "9:41", font=font(16), fill="white")
    for i in range(4):
        d.rounded_rectangle((W - 65 + i * 5, 24 - i * 3, W - 62 + i * 5, 25), radius=1, fill="white")
    d.rounded_rectangle((W - 37, 13, W - 15, 24), radius=3, outline="white", width=2)
    d.rectangle((W - 14, 16, W - 12, 21), fill="white")
    heading, actions, description, collection = UI[platform]
    d.text((W / 2, 63), heading, font=font(14), anchor="mm", fill="white")
    if actions:
        for j, symbol in enumerate(actions):
            y = 555 - (len(actions) - 1 - j) * 45
            d.ellipse((W - 39, y, W - 10, y + 29), fill=(45, 53, 63, 165))
            d.text((W - 24, y + 14), symbol, font=font(19), anchor="mm", fill="white")
    d.ellipse((12, bottom + 8, 42, bottom + 38), fill=(10, 42, 67, 255))
    d.text((50, bottom + 10), "潮序 TIDE", font=font(16), fill="white")
    d.text((14, bottom + 49), description, font=font(14), fill="white")
    if collection:
        d.rectangle((0, H - 77, W, H - 43), fill=(65, 69, 74, 220))
        d.text((15, H - 69), collection, font=font(14), fill="white")
    d.rectangle((0, H - 42, W, H), fill=(19, 20, 23, 245))
    d.text((15, H - 32), "说点什么…", font=font(14), fill="white")
    d.text((W - 105, H - 32), "♡  ☆  ○", font=font(18), fill="white")
    im = Image.alpha_composite(im, layer).convert("RGB")
    if guides:
        l, top, r, b = safe_rect(platform)
        box = ((l - x) * W / crop_width, top * H / 1920,
               (r - x) * W / crop_width, b * H / 1920)
        ImageDraw.Draw(im).rectangle(box, outline="#22A66F", width=2)
    return im


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--platform", choices=PROFILES, default="douyin")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--guides", action="store_true")
    args = parser.parse_args()
    simulate(Image.open(args.image), args.platform, args.guides).save(args.output)


if __name__ == "__main__":
    main()
