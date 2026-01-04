"""
FFmpeg Downloader
Downloads correct FFmpeg binary for:
- Windows
- macOS Intel
- macOS Apple Silicon (M1/M2/M3)
- Linux
"""

import os
import platform
import requests
import zipfile
import tarfile
import shutil
from pathlib import Path


def download(url, out):
    print(f"Downloading: {url}")
    r = requests.get(url, stream=True)
    r.raise_for_status()

    with open(out, "wb") as f:
        for chunk in r.iter_content(8192):
            f.write(chunk)

    print("✓ Downloaded")


# ================= WINDOWS =================

def setup_windows():
    dest = Path("ffmpeg/windows/bin")
    dest.mkdir(parents=True, exist_ok=True)

    url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    zip_name = "ffmpeg_win.zip"

    download(url, zip_name)

    with zipfile.ZipFile(zip_name) as z:
        for f in z.namelist():
            if f.endswith(("ffmpeg.exe", "ffprobe.exe")):
                with z.open(f) as src, open(dest / os.path.basename(f), "wb") as dst:
                    shutil.copyfileobj(src, dst)

    os.remove(zip_name)
    print("✓ Windows FFmpeg ready")


# ================= MAC =================

def setup_mac():
    machine = platform.machine().lower()

    if machine in ("arm64", "aarch64"):
        arch = "arm64"
        url = "https://www.osxexperts.net/ffmpeg61arm.zip"
    else:
        arch = "intel"
        url = "https://www.osxexperts.net/ffmpeg61intel.zip"

    dest = Path(f"ffmpeg/mac/{arch}")
    dest.mkdir(parents=True, exist_ok=True)

    zip_name = f"ffmpeg_mac_{arch}.zip"
    download(url, zip_name)

    with zipfile.ZipFile(zip_name) as z:
        z.extractall(dest)

    ffmpeg_bin = dest / "ffmpeg"
    os.chmod(ffmpeg_bin, 0o755)
    os.system(f"xattr -d com.apple.quarantine {ffmpeg_bin}")

    os.remove(zip_name)
    print(f"✓ macOS ({arch}) FFmpeg ready")


# ================= LINUX =================

def setup_linux():
    dest = Path("ffmpeg/linux")
    dest.mkdir(parents=True, exist_ok=True)

    url = "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
    tar_name = "ffmpeg_linux.tar.xz"

    download(url, tar_name)

    with tarfile.open(tar_name, "r:xz") as tar:
        for m in tar.getmembers():
            if m.name.endswith("/ffmpeg"):
                m.name = "ffmpeg"
                tar.extract(m, dest)

    os.chmod(dest / "ffmpeg", 0o755)
    os.remove(tar_name)
    print("✓ Linux FFmpeg ready")


# ================= MAIN =================

def main():
    system = platform.system()

    print("=" * 60)
    print("FFmpeg Downloader")
    print("=" * 60)

    if system == "Windows":
        setup_windows()
    elif system == "Darwin":
        setup_mac()
    elif system == "Linux":
        setup_linux()
    else:
        raise RuntimeError("Unsupported OS")

    print("\nAll done! FFmpeg binaries are ready.")


if __name__ == "__main__":
    main()
