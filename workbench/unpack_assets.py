"""Restore the bundled font from its lossless archive during setup."""
import hashlib
import lzma
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "pilot/public/brand/body.otf"
SHA256 = "9c62ceb174d7529ae4a7f2071f6531991cfadbc2f1897910b48ba951a580ac57"


def unpack():
    if FONT.exists():
        return
    data = lzma.decompress((ROOT / "assets/body.otf.xz").read_bytes())
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("字体资源校验失败，请重新获取技能仓库")
    FONT.parent.mkdir(parents=True, exist_ok=True)
    with FONT.open("xb") as output:
        output.write(data)


if __name__ == "__main__":
    unpack()
