"""Wrapper to execute /content/work/build_and_render.py in headless Blender and verify outputs."""

import glob
import os
import subprocess
import sys

RENDERS_DIR = "/content/work/renders"
KEYFRAME_FILES = [
    "cut1_start.png",
    "cut1_end.png",
    "cut2_start.png",
    "cut2_end.png",
    "cut3_start.png",
    "cut3_end.png",
]


def ensure_blender_python_deps() -> None:
    """Ensure pillow and requests are installed inside Blender's bundled Python."""
    py_bins = sorted(
        p for p in glob.glob("/opt/blender-*/5.*/python/bin/python3*")
        if not p.endswith("-config")
    )
    if not py_bins:
        return
    blender_py = py_bins[0]
    probe = subprocess.run(
        [blender_py, "-c", "import PIL, requests"],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        print(f"Installing pillow and requests into Blender Python ({blender_py})...")
        subprocess.run([blender_py, "-m", "ensurepip"], check=False)
        subprocess.run([blender_py, "-m", "pip", "install", "-q", "pillow", "requests"], check=True)


def main() -> None:
    render_mode = os.environ.get("RENDER_MODE", "KEYFRAMES").strip().upper()
    env = os.environ.copy()
    env["RENDER_MODE"] = render_mode
    env.setdefault("ADD_MINAMOA_PROXY", "1")

    script_path = "/content/work/build_and_render.py"
    if not os.path.exists(script_path):
        raise FileNotFoundError(
            f"{script_path} not found on Colab VM. Upload scripts/build_and_render.py first."
        )

    ensure_blender_python_deps()

    proc = subprocess.Popen(
        ["blender", "-b", "--python-exit-code", "1", "-P", script_path],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    rc = proc.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, proc.args)

    if render_mode == "KEYFRAMES":
        only_frames_env = os.environ.get("ONLY_FRAMES", "").strip()
        frame_map = {
            1: "cut1_start.png",
            240: "cut1_end.png",
            241: "cut2_start.png",
            480: "cut2_end.png",
            481: "cut3_start.png",
            720: "cut3_end.png",
        }
        expected = (
            [frame_map[int(x.strip())] for x in only_frames_env.split(",") if x.strip()]
            if only_frames_env
            else KEYFRAME_FILES
        )
        missing = [f for f in expected if not os.path.exists(os.path.join(RENDERS_DIR, f))]
        if missing:
            raise FileNotFoundError(f"Expected keyframe renders missing: {missing}")
        print(f"Verified {len(expected)} keyframe PNG(s) in {RENDERS_DIR}.")
    else:
        frames = [f for f in os.listdir(RENDERS_DIR) if f.startswith("frame_") and f.endswith(".png")]
        if not frames:
            raise FileNotFoundError(f"No animation frames found in {RENDERS_DIR}.")
        print(f"Verified {len(frames)} rendered animation frames in {RENDERS_DIR}.")


if __name__ == "__main__":
    main()
