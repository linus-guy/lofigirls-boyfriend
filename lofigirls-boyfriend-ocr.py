import subprocess
import sys
import time
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps

BASE_DIR = Path(__file__).resolve().parent
URL = "https://live.bilibili.com/27519423?live_from=84002&spm_id_from=333.337.0.0"
QUALITY = "best"
INTERVAL = 10
REGION = None
OUTPUT_FILE = BASE_DIR / "ocr_result.txt"
TESSDATA_DIR = BASE_DIR / "tessdata"
TESSERACT_CONFIG = f"--tessdata-dir {TESSDATA_DIR} --psm 6"
UPSCALE = 3


def open_pipeline():
    streamlink = subprocess.Popen(
        ["streamlink", "--stdout", URL, QUALITY],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    ffmpeg = subprocess.Popen(
        [
            "ffmpeg",
            "-i", "pipe:0",
            "-f", "image2pipe",
            "-vcodec", "png",
            "-vf", f"fps=1/{INTERVAL}",
            "pipe:1",
        ],
        stdin=streamlink.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    streamlink.stdout.close()
    return streamlink, ffmpeg


def iter_frames(stdout):
    buf = b""
    while True:
        chunk = stdout.read(65536)
        if not chunk:
            return
        buf += chunk
        while True:
            start = buf.find(b"\x89PNG\r\n\x1a\n")
            if start < 0:
                buf = buf[-7:]
                break
            buf = buf[start:]
            end = buf.find(b"IEND")
            if end < 0:
                break
            yield buf[: end + 8]
            buf = buf[end + 8 :]


def ocr_frame(png_bytes):
    img = Image.open(BytesIO(png_bytes))
    if REGION is not None:
        img = img.crop(REGION)
    img = img.convert("L")
    img = img.resize((img.width * UPSCALE, img.height * UPSCALE), Image.LANCZOS)
    img = ImageOps.autocontrast(img)
    text = pytesseract.image_to_string(img, lang="eng", config=TESSERACT_CONFIG)
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def main():
    while True:
        streamlink = ffmpeg = None
        try:
            streamlink, ffmpeg = open_pipeline()
            for png_bytes in iter_frames(ffmpeg.stdout):
                lines = ocr_frame(png_bytes)
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if lines:
                    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
                        for ln in lines:
                            f.write(f"{stamp}\t{ln}\n")
                    print(stamp, " | ".join(lines))
                else:
                    print(stamp, "(no text)")
        except Exception as exc:
            print(f"pipeline error: {exc}", file=sys.stderr)
        finally:
            for proc in (ffmpeg, streamlink):
                if proc is not None:
                    proc.kill()
        time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
