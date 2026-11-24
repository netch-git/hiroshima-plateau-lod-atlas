"""Download Hiroshima 2024 PLATEAU CityGML ZIP and extract the 28 target corridor meshes."""

import glob
import os
import re
import subprocess
import zipfile

RAW_GML_DIR = "/content/work/raw_gml"
TMP_ZIP_PATH = "/tmp/plateau_hiroshima.zip"

TARGET_MESHES = {
    "51324326", "51324327", "51324328", "51324329",
    "51324336", "51324337", "51324338", "51324339",
    "51324346", "51324347", "51324348", "51324349",
    "51324356", "51324357", "51324358", "51324359",
    "51324366", "51324367", "51324368", "51324369",
    "51324376", "51324377", "51324378", "51324379",
    "51324386", "51324387", "51324388", "51324389",
}

MESH_CODE_PATTERN = re.compile(r"(5132\d{4})")


def find_existing_target_gmls() -> list[str]:
    """Return existing target building/bridge CityGML files under RAW_GML_DIR."""
    matched = []
    for mesh in sorted(TARGET_MESHES):
        matched.extend(glob.glob(f"{RAW_GML_DIR}/**/udx/bldg/{mesh}_bldg_*.gml", recursive=True))
        matched.extend(glob.glob(f"{RAW_GML_DIR}/**/udx/brid/{mesh}_brid_*.gml", recursive=True))
    return matched


def should_extract_member(member_name: str) -> bool:
    """Keep target 28-mesh GML/appearance files, codelists, and schemas; skip unrelated meshes."""
    norm = member_name.replace("\\", "/")
    if norm.endswith("/"):
        return False

    codes = MESH_CODE_PATTERN.findall(norm)
    if codes:
        if not any(code in TARGET_MESHES for code in codes):
            return False
        return ("/udx/bldg/" in f"/{norm}" or "/udx/brid/" in f"/{norm}")

    if "/codelists/" in f"/{norm}" or "/schemas/" in f"/{norm}" or "/appearance/" in f"/{norm.lower()}":
        return True
    if "/udx/bldg/" in f"/{norm}" or "/udx/brid/" in f"/{norm}":
        return not norm.lower().endswith(".gml")
    return False


def main() -> None:
    os.makedirs(RAW_GML_DIR, exist_ok=True)
    existing = find_existing_target_gmls()
    if existing:
        print(f"Found {len(existing)} existing target CityGML files in {RAW_GML_DIR}; skipping download.")
        return

    plateau_url = os.environ.get("PLATEAU_ZIP_URL", "").strip()
    if not plateau_url:
        raise RuntimeError(
            "PLATEAU_ZIP_URL environment variable is not set and no target CityGML files exist "
            f"under {RAW_GML_DIR}. Pass --env PLATEAU_ZIP_URL=<url> after inspecting "
            "https://www.geospatial.jp/ckan/dataset/plateau-34100-hiroshima-shi-2024."
        )

    print(f"Downloading PLATEAU CityGML archive from {plateau_url} ...")
    subprocess.run(["wget", "-q", "-O", TMP_ZIP_PATH, plateau_url], check=True)

    extracted = 0
    with zipfile.ZipFile(TMP_ZIP_PATH, "r") as zf:
        for info in zf.infolist():
            if should_extract_member(info.filename):
                zf.extract(info, RAW_GML_DIR)
                extracted += 1

    if os.path.exists(TMP_ZIP_PATH):
        os.remove(TMP_ZIP_PATH)

    target_gmls = find_existing_target_gmls()
    tex_files = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff"):
        tex_files.extend(glob.glob(f"{RAW_GML_DIR}/**/{ext}", recursive=True))
    print(
        f"Extracted {extracted} files; located {len(target_gmls)} target CityGML files "
        f"and {len(tex_files)} appearance texture files."
    )
    if not target_gmls:
        raise FileNotFoundError(
            f"No target 28-mesh CityGML files were found after extracting {plateau_url}."
        )


if __name__ == "__main__":
    main()
