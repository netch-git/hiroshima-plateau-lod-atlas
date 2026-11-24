"""Convert the 28 Hiroshima corridor CityGML meshes into hybrid textured LOD2 + LOD1 EPSG:6671 OBJ."""

import glob
import json
import os
import re
import subprocess

from pyproj import Transformer

RAW_GML_DIR = "/content/work/raw_gml"
OBJ_OUTPUT_DIR = "/content/work/obj/hiroshima_corridor"
ORIGIN_META_PATH = os.path.join(OBJ_OUTPUT_DIR, "origin_meta.json")

TARGET_MESHES = [
    "51324326", "51324327", "51324328", "51324329",
    "51324336", "51324337", "51324338", "51324339",
    "51324346", "51324347", "51324348", "51324349",
    "51324356", "51324357", "51324358", "51324359",
    "51324366", "51324367", "51324368", "51324369",
    "51324376", "51324377", "51324378", "51324379",
    "51324386", "51324387", "51324388", "51324389",
]

LOWER_RE = re.compile(r"<gml:lowerCorner>\s*([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s*</gml:lowerCorner>")
UPPER_RE = re.compile(r"<gml:upperCorner>\s*([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s*</gml:upperCorner>")


def collect_gml_files() -> tuple[list[str], list[str]]:
    """Return (building_gmls, bridge_gmls) for the 28 target corridor meshes."""
    bldg_files, brid_files = [], []
    for mesh in TARGET_MESHES:
        bldg_files.extend(glob.glob(f"{RAW_GML_DIR}/**/udx/bldg/{mesh}_bldg_*.gml", recursive=True))
        brid_files.extend(glob.glob(f"{RAW_GML_DIR}/**/udx/brid/{mesh}_brid_*.gml", recursive=True))
    return sorted(set(bldg_files)), sorted(set(brid_files))


def has_plateau_texture(gml_path: str) -> bool:
    """Return True if a CityGML file contains appearance/texture definitions."""
    with open(gml_path, "r", encoding="utf-8", errors="ignore") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                return False
            if "ParameterizedTexture" in chunk or "app:Appearance" in chunk:
                return True


def compute_gml_epsg6671_bounds(gml_files: list[str]) -> dict[str, float]:
    """Compute overall EPSG:6671 bounding box and midpoint from GML envelopes."""
    transformer = Transformer.from_crs("EPSG:6697", "EPSG:6671", always_xy=True)
    chk_e, chk_n = transformer.transform(132.47542, 34.39772)
    if abs(chk_e - 28387.7) > 50.0 or abs(chk_n - (-177702.8)) > 50.0:
        raise RuntimeError(
            f"Unexpected EPSG:6671 axis check result for Hiroshima Station: ({chk_e}, {chk_n})"
        )

    lat_min = lon_min = z_min = float("inf")
    lat_max = lon_max = z_max = float("-inf")
    parsed = 0

    for fp in gml_files:
        with open(fp, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(8192)
        m_lo = LOWER_RE.search(head)
        m_hi = UPPER_RE.search(head)
        if not m_lo or not m_hi:
            continue
        la1, lo1, z1 = map(float, m_lo.groups())
        la2, lo2, z2 = map(float, m_hi.groups())
        lat_min = min(lat_min, la1, la2)
        lat_max = max(lat_max, la1, la2)
        lon_min = min(lon_min, lo1, lo2)
        lon_max = max(lon_max, lo1, lo2)
        z_min = min(z_min, z1, z2)
        z_max = max(z_max, z1, z2)
        parsed += 1

    if parsed == 0:
        raise RuntimeError("Could not parse <gml:lowerCorner>/<gml:upperCorner> from any CityGML file.")

    corners = [
        transformer.transform(lon_min, lat_min),
        transformer.transform(lon_min, lat_max),
        transformer.transform(lon_max, lat_min),
        transformer.transform(lon_max, lat_max),
    ]
    es = [c[0] for c in corners]
    ns = [c[1] for c in corners]
    e_min, e_max = min(es), max(es)
    n_min, n_max = min(ns), max(ns)
    return {
        "e_mid": (e_min + e_max) / 2.0,
        "n_mid": (n_min + n_max) / 2.0,
        "z_mid": (z_min + z_max) / 2.0,
        "e_min": e_min,
        "e_max": e_max,
        "n_min": n_min,
        "n_max": n_max,
        "z_min": z_min,
        "z_max": z_max,
    }


def scan_obj_bounds(obj_path: str) -> tuple[float, float, float, float, float, float, int]:
    """Return (xmin, xmax, ymin, ymax, zmin, zmax, vert_count) for one OBJ file."""
    xmin = ymin = zmin = float("inf")
    xmax = ymax = zmax = float("-inf")
    vert_count = 0
    with open(obj_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                    if x < xmin:
                        xmin = x
                    if x > xmax:
                        xmax = x
                    if y < ymin:
                        ymin = y
                    if y > ymax:
                        ymax = y
                    if z < zmin:
                        zmin = z
                    if z > zmax:
                        zmax = z
                    vert_count += 1
    return xmin, xmax, ymin, ymax, zmin, zmax, vert_count


def run_nusamai_layer(layer_name: str, use_lod: str, gml_files: list[str]) -> str:
    """Run nusamai OBJ conversion for one layer and log generated .mtl/textures."""
    out_dir = os.path.join(OBJ_OUTPUT_DIR, layer_name)
    os.makedirs(out_dir, exist_ok=True)
    bldg_obj = os.path.join(out_dir, "bldg_Building", "bldg_Building.obj")
    if not os.path.exists(bldg_obj):
        cmd = [
            "nusamai",
            "--sink", "obj",
            "--epsg", "6671",
            "-t", f"use_lod={use_lod}",
            "-o", "limit_texture_resolution=true",
            "--output", out_dir,
            *gml_files,
        ]
        subprocess.run(cmd, check=True)

    mtl_files = sorted(glob.glob(f"{out_dir}/**/*.mtl", recursive=True))
    tex_files = sorted(glob.glob(f"{out_dir}/**/textures/*", recursive=True))
    map_kd_count = 0
    for mtl in mtl_files:
        with open(mtl, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        fixed = content.replace("\\", "/")
        if fixed != content:
            with open(mtl, "w", encoding="utf-8") as f:
                f.write(fixed)
        map_kd_count += sum(1 for ln in fixed.splitlines() if ln.strip().startswith("map_Kd "))
    print(
        f"[{layer_name}] use_lod={use_lod}: mtl={len(mtl_files)}, "
        f"textures={len(tex_files)}, map_Kd_entries={map_kd_count}",
        flush=True,
    )
    return out_dir


def compute_bridge_exact_midpoint(brid_gml_path: str) -> tuple[float, float, float]:
    """Compute exact EPSG:6671 midpoint (e, n, z) from bridge GML posList vertices."""
    txt = open(brid_gml_path, "r", encoding="utf-8", errors="ignore").read()
    transformer = Transformer.from_crs("EPSG:6697", "EPSG:6671", always_xy=True)
    e_min = n_min = z_min = float("inf")
    e_max = n_max = z_max = float("-inf")
    count = 0
    for m in re.finditer(r"<gml:posList[^>]*>([^<]+)</gml:posList>", txt):
        vals = [float(x) for x in m.group(1).split()]
        for i in range(0, len(vals) - 2, 3):
            lat, lon, z = vals[i], vals[i + 1], vals[i + 2]
            e, n = transformer.transform(lon, lat)
            e_min, e_max = min(e_min, e), max(e_max, e)
            n_min, n_max = min(n_min, n), max(n_max, n)
            z_min, z_max = min(z_min, z), max(z_max, z)
            count += 1
    if count == 0:
        raise RuntimeError(f"No posList vertices found in {brid_gml_path}")
    return (e_min + e_max) / 2.0, (n_min + n_max) / 2.0, (z_min + z_max) / 2.0


def layer_meta_from_bridge(layer_dir: str, brid_mid: tuple[float, float, float]) -> dict[str, float]:
    """Compute exact EPSG:6671 midpoint for a nusamai layer using its exported brid_Bridge.obj."""
    brid_obj = os.path.join(layer_dir, "brid_Bridge", "brid_Bridge.obj")
    bx0, bx1, by0, by1, bz0, bz1, nverts = scan_obj_bounds(brid_obj)
    if nverts == 0:
        raise RuntimeError(f"Empty bridge OBJ: {brid_obj}")
    bx_mid = (bx0 + bx1) / 2.0
    by_mid = (by0 + by1) / 2.0
    bz_mid = (bz0 + bz1) / 2.0
    return {
        "e_mid": brid_mid[0] - bx_mid,
        "n_mid": brid_mid[1] + bz_mid,
        "z_mid": brid_mid[2] - by_mid,
    }


def main() -> None:
    bldg_files, brid_files = collect_gml_files()
    print(f"Found {len(bldg_files)} building GML and {len(brid_files)} bridge GML files.", flush=True)
    if not bldg_files or not brid_files:
        raise FileNotFoundError(f"Target CityGML files not found under {RAW_GML_DIR}.")

    textured_bldg = [fp for fp in bldg_files if has_plateau_texture(fp)]
    untextured_bldg = [fp for fp in bldg_files if fp not in set(textured_bldg)]
    print(
        f"Split building meshes: {len(textured_bldg)} textured (LOD2) + "
        f"{len(untextured_bldg)} untextured (LOD1).",
        flush=True,
    )
    if not textured_bldg:
        raise RuntimeError("No textured CityGML building files found among target 28 meshes.")

    brid_mid = compute_bridge_exact_midpoint(brid_files[0])
    print(f"Exact bridge EPSG:6671 midpoint=({brid_mid[0]:.2f}, {brid_mid[1]:.2f}, {brid_mid[2]:.2f})", flush=True)

    tex_dir = run_nusamai_layer("textured", "textured_max_lod", [*textured_bldg, *brid_files])
    layers: dict[str, dict[str, float]] = {
        "textured": layer_meta_from_bridge(tex_dir, brid_mid),
    }

    if untextured_bldg:
        untex_dir = run_nusamai_layer("untextured", "max_lod", [*untextured_bldg, *brid_files])
        layers["untextured"] = layer_meta_from_bridge(untex_dir, brid_mid)

    with open(ORIGIN_META_PATH, "w", encoding="utf-8") as f:
        json.dump({"layers": layers}, f, indent=2)
    print(f"OBJ conversion complete: {OBJ_OUTPUT_DIR} (wrote {ORIGIN_META_PATH})", flush=True)


if __name__ == "__main__":
    main()
