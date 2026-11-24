"""Provision Blender 5.2.4 LTS, X11/GL runtime libs, GIS packages, and nusamai on Colab VM."""

import glob
import os
import shutil
import subprocess
import tarfile
import zipfile

BLENDER_MAJOR = "5.2"
BLENDER_VERSION = "5.2.4"
BLENDER_TARBALL = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_URL = f"https://download.blender.org/release/Blender{BLENDER_MAJOR}/{BLENDER_TARBALL}"
BLENDER_DIR = f"/opt/blender-{BLENDER_VERSION}-linux-x64"

WORK_DIRS = (
    "/content/work/raw_gml",
    "/content/work/obj",
    "/content/work/renders",
)

APT_PACKAGES = [
    "wget",
    "xz-utils",
    "ffmpeg",
    "unzip",
    "libx11-6",
    "libxi6",
    "libxxf86vm1",
    "libxfixes3",
    "libxrender1",
    "libxkbcommon0",
    "libsm6",
    "libice6",
    "libgl1",
    "libegl1",
]

PIP_PACKAGES = ["pillow", "numpy", "requests", "pyproj"]


def install_system_and_python_deps() -> None:
    """Create work directories and install required OS and Python packages."""
    for d in WORK_DIRS:
        os.makedirs(d, exist_ok=True)

    subprocess.run(["apt-get", "-qq", "update"], check=True)
    subprocess.run(["apt-get", "-qq", "install", "-y", *APT_PACKAGES], check=True)
    subprocess.run(["pip", "-q", "install", *PIP_PACKAGES], check=True)


def install_blender() -> None:
    """Download and link Blender 5.2.4 LTS and install GIS deps into Blender's Python."""
    blender_bin = f"{BLENDER_DIR}/blender"
    if not os.path.exists(blender_bin):
        tmp_archive = f"/tmp/{BLENDER_TARBALL}"
        subprocess.run(["wget", "-q", "-O", tmp_archive, BLENDER_URL], check=True)
        subprocess.run(["tar", "-xf", tmp_archive, "-C", "/opt"], check=True)
        if os.path.exists(tmp_archive):
            os.remove(tmp_archive)
    subprocess.run(["ln", "-sf", blender_bin, "/usr/local/bin/blender"], check=True)

    py_bins = sorted(
        p for p in glob.glob(f"{BLENDER_DIR}/{BLENDER_MAJOR}/python/bin/python3*")
        if not p.endswith("-config")
    )
    if py_bins:
        blender_py = py_bins[0]
        subprocess.run([blender_py, "-m", "ensurepip"], check=False)
        subprocess.run([blender_py, "-m", "pip", "install", "-q", "pillow", "requests"], check=True)


def install_nusamai() -> None:
    """Download and install nusamai Linux x86_64 binary from NUSAMAI_RELEASE_URL."""
    nusamai_url = os.environ.get("NUSAMAI_RELEASE_URL", "").strip()
    target_bin = "/usr/local/bin/nusamai"
    if os.path.exists(target_bin):
        return
    if not nusamai_url:
        print("Warning: NUSAMAI_RELEASE_URL is not set; skipping nusamai installation.")
        return

    extract_dir = "/tmp/nusamai_extract"
    shutil.rmtree(extract_dir, ignore_errors=True)
    os.makedirs(extract_dir, exist_ok=True)

    lower_url = nusamai_url.lower()
    if lower_url.endswith(".zip"):
        archive_path = "/tmp/nusamai.zip"
        subprocess.run(["wget", "-q", "-O", archive_path, nusamai_url], check=True)
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(extract_dir)
    else:
        archive_path = "/tmp/nusamai.tar.gz"
        subprocess.run(["wget", "-q", "-O", archive_path, nusamai_url], check=True)
        with tarfile.open(archive_path, "r:*") as tf:
            tf.extractall(extract_dir)

    found_bin = None
    for root, _, files in os.walk(extract_dir):
        if "nusamai" in files:
            found_bin = os.path.join(root, "nusamai")
            break

    if not found_bin:
        raise FileNotFoundError(f"Could not locate 'nusamai' executable inside {nusamai_url}")

    subprocess.run(["install", "-m", "755", found_bin, target_bin], check=True)
    shutil.rmtree(extract_dir, ignore_errors=True)
    if os.path.exists(archive_path):
        os.remove(archive_path)


def verify_environment() -> None:
    """Print installed Blender, nusamai, and NVIDIA GPU information."""
    blender_ver = subprocess.check_output(["blender", "--version"], text=True).splitlines()[0]
    print("Blender:", blender_ver)

    if os.path.exists("/usr/local/bin/nusamai"):
        nusamai_ver = subprocess.check_output(["nusamai", "--version"], text=True).strip()
        print("nusamai:", nusamai_ver)

    subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"],
        check=True,
    )


def main() -> None:
    install_system_and_python_deps()
    install_blender()
    install_nusamai()
    verify_environment()


if __name__ == "__main__":
    main()
