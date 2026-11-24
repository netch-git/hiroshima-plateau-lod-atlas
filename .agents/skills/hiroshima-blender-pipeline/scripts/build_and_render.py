"""Build Hiroshima Dec 15 16:30 JST sunset 3D scene and render drone keyframes in Blender 5.2 LTS."""

import glob
import io
import json
import math
import os

import bmesh
import bpy
import numpy as np
import requests
from PIL import Image

RENDER_MODE = os.environ.get("RENDER_MODE", "KEYFRAMES").strip().upper()
ADD_MINAMOA_PROXY = os.environ.get("ADD_MINAMOA_PROXY", "1").strip().lower() not in {
    "0", "false", "no", "off"
}
REUSE_BLEND = os.environ.get("REUSE_BLEND", "0").strip().lower() in {
    "1", "true", "yes", "on"
}
BLEND_PATH = "/content/work/hiroshima_drone.blend"
ORIGIN_META_PATH = "/content/work/obj/hiroshima_corridor/origin_meta.json"

SUN_ELEV_DEG = 4.91
SUN_AZIMUTH_DEG = 237.51
ORIGIN_E = 28387.7
ORIGIN_N = -177702.8
ORIGIN_LON = 132.47542
ORIGIN_LAT = 34.39772
GSI_HEADERS = {"User-Agent": "HiroshimaDroneFlow/1.0"}


def configure_cycles_device(scene: bpy.types.Scene) -> None:
    """Configure Cycles with OPTIX -> CUDA -> CPU automatic fallback."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    for device_type in ("OPTIX", "CUDA"):
        gpu_devs = (
            [d for d in prefs.get_devices_for_type(device_type) if d.type != "CPU"]
            if hasattr(prefs, "get_devices_for_type")
            else []
        )
        if gpu_devs:
            prefs.compute_device_type = device_type
            prefs.get_devices()
            for dev in prefs.devices:
                dev.use = dev.type != "CPU"
            scene.cycles.device = "GPU"
            print(
                f"[Cycles] Using GPU backend: {device_type} ({len(gpu_devs)} device(s))",
                flush=True,
            )
            return

    prefs.compute_device_type = "NONE"
    scene.cycles.device = "CPU"
    print("[Cycles] Falling back to CPU rendering.", flush=True)


def configure_render_and_color(scene: bpy.types.Scene) -> None:
    """Apply Cycles memory-saving settings, resolution, and AgX color management."""
    configure_cycles_device(scene)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.samples = 64 if RENDER_MODE == "KEYFRAMES" else 36
    scene.cycles.max_bounces = 4
    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = False

    scene.render.use_simplify = True
    if hasattr(scene.cycles, "texture_limit_render"):
        scene.cycles.texture_limit_render = "2048"

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -2.8


def configure_world_sky(scene: bpy.types.Scene) -> None:
    """Configure Blender 5.2 MULTIPLE_SCATTERING sky for Dec 15 16:30 JST sunset."""
    world = bpy.data.worlds.new("Hiroshima_Dec_Sunset")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(0.65)
    sky.sun_intensity = 1.0
    sky.sun_elevation = math.radians(SUN_ELEV_DEG)
    sky.sun_rotation = math.radians(SUN_AZIMUTH_DEG)
    sky.altitude = 150.0
    sky.air_density = 1.15
    sky.aerosol_density = 1.6
    sky.ozone_density = 1.4

    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def lonlat_to_tile(lon: float, lat: float, z: int) -> tuple[int, int]:
    """Convert WGS84 lon/lat to XYZ slippy tile indices."""
    n = 2.0 ** z
    xt = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    yt = int((1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n)
    return xt, yt


def tile_to_lonlat(tx: int, ty: int, z: int) -> tuple[float, float]:
    """Convert XYZ tile corner indices to WGS84 lon/lat."""
    n = 2.0 ** z
    lon = tx / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * ty / n))))
    return lon, lat


def fetch_dem_tile(z: int, x: int, y: int) -> np.ndarray:
    """Fetch GSI elevation PNG tile with dem5a -> dem5b -> dem fallback."""
    for layer in ("dem5a_png", "dem5b_png", "dem_png"):
        url = f"https://cyberjapandata.gsi.go.jp/xyz/{layer}/{z}/{x}/{y}.png"
        r = requests.get(url, headers=GSI_HEADERS, timeout=15)
        if r.status_code == 200:
            arr = np.array(Image.open(io.BytesIO(r.content)).convert("RGB"), dtype=np.int64)
            v = (arr[:, :, 0] << 16) + (arr[:, :, 1] << 8) + arr[:, :, 2]
            return np.where(
                v == 8388608,
                0.0,
                np.where(v < 8388608, v * 0.01, (v - 16777216) * 0.01),
            )
    return np.zeros((256, 256), dtype=np.float32)


def build_gsi_terrain(scene: bpy.types.Scene) -> None:
    """Download GSI DEM and seamlessphoto tiles and construct terrain mesh."""
    z_dem = 15
    x_min, y_min = lonlat_to_tile(132.445, 34.410, z_dem)
    x_max, y_max = lonlat_to_tile(132.495, 34.345, z_dem)

    rows, photo_rows = [], []
    for ty in range(y_min, y_max + 1):
        row_h, row_p = [], []
        for tx in range(x_min, x_max + 1):
            row_h.append(fetch_dem_tile(z_dem, tx, ty))
            photo_url = f"https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z_dem}/{tx}/{ty}.jpg"
            pr = requests.get(photo_url, headers=GSI_HEADERS, timeout=15)
            pimg = (
                Image.open(io.BytesIO(pr.content)).convert("RGB")
                if pr.status_code == 200
                else Image.new("RGB", (256, 256), (40, 55, 70))
            )
            row_p.append(np.array(pimg))
        rows.append(np.concatenate(row_h, axis=1))
        photo_rows.append(np.concatenate(row_p, axis=1))

    dem_full = np.concatenate(rows, axis=0)
    photo_full = np.concatenate(photo_rows, axis=0)
    ortho_path = "/content/work/gsi_ortho.jpg"
    Image.fromarray(photo_full).save(ortho_path, quality=90)

    step = 2
    sub_dem = dem_full[::step, ::step]
    ny, nx = sub_dem.shape

    lon_w, lat_n = tile_to_lonlat(x_min, y_min, z_dem)
    lon_e, lat_s = tile_to_lonlat(x_max + 1, y_max + 1, z_dem)
    m_per_deg_lat = 110929.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(34.385))

    x0_m = (lon_w - ORIGIN_LON) * m_per_deg_lon
    x1_m = (lon_e - ORIGIN_LON) * m_per_deg_lon
    y0_m = (lat_n - ORIGIN_LAT) * m_per_deg_lat
    y1_m = (lat_s - ORIGIN_LAT) * m_per_deg_lat

    mesh = bpy.data.meshes.new("Hiroshima_Terrain")
    obj_terr = bpy.data.objects.new("Hiroshima_Terrain", mesh)
    scene.collection.objects.link(obj_terr)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    verts = []
    for iy in range(ny):
        v_row = []
        wy = y0_m + (y1_m - y0_m) * (iy / (ny - 1))
        for ix in range(nx):
            wx = x0_m + (x1_m - x0_m) * (ix / (nx - 1))
            v_row.append(bm.verts.new((wx, wy, float(sub_dem[iy, ix]))))
        verts.append(v_row)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            face = bm.faces.new(
                (verts[iy][ix], verts[iy + 1][ix], verts[iy + 1][ix + 1], verts[iy][ix + 1])
            )
            uvs = [
                (ix / (nx - 1), 1.0 - iy / (ny - 1)),
                (ix / (nx - 1), 1.0 - (iy + 1) / (ny - 1)),
                ((ix + 1) / (nx - 1), 1.0 - (iy + 1) / (ny - 1)),
                ((ix + 1) / (nx - 1), 1.0 - iy / (ny - 1)),
            ]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    mat_t = bpy.data.materials.new("GSI_Ortho_Mat")
    mat_t.use_nodes = True
    t_nt = mat_t.node_tree
    bsdf = t_nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    tex_img = t_nt.nodes.new("ShaderNodeTexImage")
    tex_img.image = bpy.data.images.load(ortho_path)
    t_nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Base Color"])
    obj_terr.data.materials.append(mat_t)


def verify_imported_textures(imported_objs: list[bpy.types.Object], require_textures: bool) -> None:
    """Verify ShaderNodeTexImage links and image file existence on imported materials."""
    seen_mats: set[str] = set()
    tex_nodes = 0
    linked_base_color = 0
    valid_images = 0
    missing_images = 0

    for obj in imported_objs:
        for mat in obj.data.materials:
            if mat is None or mat.name in seen_mats:
                continue
            seen_mats.add(mat.name)
            if not mat.use_nodes or mat.node_tree is None:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            base_links = bsdf.inputs["Base Color"].links if bsdf else []
            for node in mat.node_tree.nodes:
                if node.type != "TEX_IMAGE":
                    continue
                tex_nodes += 1
                if any(lk.from_node == node for lk in base_links):
                    linked_base_color += 1
                if node.image is not None:
                    abs_path = bpy.path.abspath(node.image.filepath)
                    if abs_path and os.path.exists(abs_path):
                        valid_images += 1
                    else:
                        missing_images += 1
                else:
                    missing_images += 1

    print(
        f"[TEXTURE CHECK] materials={len(seen_mats)}, tex_nodes={tex_nodes}, "
        f"linked_base_color={linked_base_color}, valid_images={valid_images}, "
        f"missing_images={missing_images}",
        flush=True,
    )
    if missing_images > 0:
        raise RuntimeError(f"Detected {missing_images} missing image texture path(s) on imported PLATEAU OBJs.")
    if require_textures and linked_base_color == 0:
        raise RuntimeError("No ShaderNodeTexImage nodes linked to Base Color on textured PLATEAU layer.")


def import_plateau_objs() -> None:
    """Import hybrid textured LOD2 + untextured LOD1 PLATEAU OBJ layers with origin_meta.json."""
    if not os.path.exists(ORIGIN_META_PATH):
        raise FileNotFoundError(f"Missing {ORIGIN_META_PATH}; re-run convert_plateau.py.")

    with open(ORIGIN_META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    layers = meta.get("layers", {})
    if not layers:
        raise RuntimeError(f"No 'layers' found in {ORIGIN_META_PATH}.")

    imported_count = 0
    textured_objs: list[bpy.types.Object] = []
    min_bounds = np.array([np.inf, np.inf, np.inf], dtype=np.float64)
    max_bounds = np.array([-np.inf, -np.inf, -np.inf], dtype=np.float64)

    for layer_name in ("textured", "untextured"):
        if layer_name not in layers:
            continue
        layer_meta = layers[layer_name]
        dx = float(layer_meta["e_mid"]) - ORIGIN_E
        dy = float(layer_meta["n_mid"]) - ORIGIN_N
        dz = float(layer_meta["z_mid"])
        layer_dir = os.path.join("/content/work/obj/hiroshima_corridor", layer_name)
        obj_files = sorted(glob.glob(f"{layer_dir}/**/*.obj", recursive=True))
        if layer_name == "untextured":
            # Avoid duplicating bridges already imported from the textured layer.
            obj_files = [fp for fp in obj_files if "brid_Bridge" not in fp]

        print(
            f"[PLATEAU:{layer_name}] Importing {len(obj_files)} OBJ(s) with shift=({dx:.2f}, {dy:.2f}, {dz:.2f})",
            flush=True,
        )
        for fp in obj_files:
            before = set(bpy.data.objects)
            bpy.ops.wm.obj_import(filepath=fp, forward_axis="NEGATIVE_Z", up_axis="Y")
            for obj in sorted(set(bpy.data.objects) - before, key=lambda o: o.name):
                obj.location = (0.0, 0.0, 0.0)
                obj.rotation_euler = (0.0, 0.0, 0.0)
                if obj.type != "MESH" or len(obj.data.vertices) == 0:
                    continue

                n_verts = len(obj.data.vertices)
                flat = np.empty(n_verts * 3, dtype=np.float32)
                obj.data.vertices.foreach_get("co", flat)
                pts = flat.reshape((n_verts, 3)).astype(np.float64)
                new_pts = np.empty_like(pts)
                new_pts[:, 0] = pts[:, 0] + dx
                new_pts[:, 1] = -pts[:, 2] + dy
                new_pts[:, 2] = pts[:, 1] + dz
                obj.data.vertices.foreach_set("co", new_pts.astype(np.float32).ravel())
                obj.data.update()

                obj_min = new_pts.min(axis=0)
                obj_max = new_pts.max(axis=0)
                print(
                    f"[PLATEAU:{layer_name}] {obj.name}: "
                    f"X=[{obj_min[0]:.1f}, {obj_max[0]:.1f}], "
                    f"Y=[{obj_min[1]:.1f}, {obj_max[1]:.1f}], "
                    f"Z=[{obj_min[2]:.1f}, {obj_max[2]:.1f}]",
                    flush=True,
                )
                min_bounds = np.minimum(min_bounds, obj_min)
                max_bounds = np.maximum(max_bounds, obj_max)
                imported_count += 1
                if layer_name == "textured":
                    textured_objs.append(obj)

    if imported_count == 0:
        raise RuntimeError("No non-empty PLATEAU mesh objects were imported.")

    verify_imported_textures(textured_objs, require_textures=True)

    print(
        f"[PLATEAU] Imported {imported_count} mesh(es). Local bounds: "
        f"X=[{min_bounds[0]:.1f}, {max_bounds[0]:.1f}], "
        f"Y=[{min_bounds[1]:.1f}, {max_bounds[1]:.1f}], "
        f"Z=[{min_bounds[2]:.1f}, {max_bounds[2]:.1f}]",
        flush=True,
    )
    if (
        min_bounds[0] >= 500.0 or max_bounds[0] <= -1000.0
        or min_bounds[1] >= 500.0 or max_bounds[1] <= -3500.0
        or min_bounds[2] < -30.0 or min_bounds[2] > 50.0
        or max_bounds[2] < 50.0
    ):
        raise RuntimeError("Imported PLATEAU bounds do not match expected Hiroshima corridor.")


def add_minamoa_proxy() -> None:
    """Add 2-part 2025 minamoa (42m station/commercial wing + 100m Hotel Granvia tower)."""
    facade_tex_path = "/content/work/minamoa_facade.jpg"

    # 1. Low-rise station & commercial wing (210m x 60m, Z=3m..45m)
    mesh = bpy.data.meshes.new("Minamoa_Main_2025")
    m_obj = bpy.data.objects.new("Minamoa_Main_2025", mesh)
    bpy.context.scene.collection.objects.link(m_obj)

    hx, hy = 105.0, 30.0
    cx, cy = 0.0, -40.0
    z0, z1 = 3.0, 45.0
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_bot = [
        bm.verts.new((cx - hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy + hy, z0)),
        bm.verts.new((cx - hx, cy + hy, z0)),
    ]
    v_top = [
        bm.verts.new((cx - hx, cy - hy, z1)),
        bm.verts.new((cx + hx, cy - hy, z1)),
        bm.verts.new((cx + hx, cy + hy, z1)),
        bm.verts.new((cx - hx, cy + hy, z1)),
    ]
    # Side walls (material slot 0 = facade)
    for i in range(4):
        j = (i + 1) % 4
        face = bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
        face.material_index = 0
        for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_layer].uv = uv
    # Rooftop (material slot 1 = roof)
    roof_face = bm.faces.new((v_top[0], v_top[1], v_top[2], v_top[3]))
    roof_face.material_index = 1
    for loop, uv in zip(roof_face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    mat_facade = bpy.data.materials.new("Minamoa_Facade_Mat")
    mat_facade.use_nodes = True
    f_nt = mat_facade.node_tree
    f_bsdf = f_nt.nodes["Principled BSDF"]
    f_bsdf.inputs["Roughness"].default_value = 0.35
    f_bsdf.inputs["Metallic"].default_value = 0.15
    if os.path.exists(facade_tex_path):
        tex = f_nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(facade_tex_path)
        f_nt.links.new(tex.outputs["Color"], f_bsdf.inputs["Base Color"])
        print(f"[Minamoa] Applied rectified facade texture: {facade_tex_path}", flush=True)
    else:
        f_bsdf.inputs["Base Color"].default_value = (0.36, 0.38, 0.42, 1.0)

    mat_roof = bpy.data.materials.new("Minamoa_Roof_Mat")
    mat_roof.use_nodes = True
    r_bsdf = mat_roof.node_tree.nodes["Principled BSDF"]
    r_bsdf.inputs["Base Color"].default_value = (0.48, 0.50, 0.52, 1.0)
    r_bsdf.inputs["Roughness"].default_value = 0.65

    m_obj.data.materials.append(mat_facade)
    m_obj.data.materials.append(mat_roof)

    # 2. High-rise Hotel Granvia tower on west-center side (Z=44m..100m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-55.0, -32.0, 72.0))
    t_obj = bpy.context.active_object
    t_obj.name = "Minamoa_Hotel_Tower_2025"
    t_obj.scale = (52.0, 28.0, 56.0)
    mat_t = bpy.data.materials.new("Hotel_Tower_Mat")
    mat_t.use_nodes = True
    t_bsdf = mat_t.node_tree.nodes["Principled BSDF"]
    t_bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.62, 1.0)
    t_bsdf.inputs["Metallic"].default_value = 0.25
    t_bsdf.inputs["Roughness"].default_value = 0.25
    t_obj.data.materials.append(mat_t)


def make_nurbs_curve(
    scene: bpy.types.Scene, name: str, pts: list[tuple[float, float, float]], frames: int = 720
) -> bpy.types.Object:
    """Create a 3D NURBS path curve."""
    cdata = bpy.data.curves.new(name, type="CURVE")
    cdata.dimensions = "3D"
    cdata.path_duration = frames
    spline = cdata.splines.new("NURBS")
    spline.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        spline.points[i].co = (x, y, z, 1.0)
    spline.use_endpoint_u = True
    cobj = bpy.data.objects.new(name, cdata)
    scene.collection.objects.link(cobj)
    return cobj


def bind_follow_path(obj: bpy.types.Object, curve_obj: bpy.types.Object, end_frame: int = 720) -> None:
    """Attach a FOLLOW_PATH constraint animated from frame 1 to end_frame."""
    con = obj.constraints.new("FOLLOW_PATH")
    con.target = curve_obj
    con.use_fixed_location = True
    con.offset_factor = 0.0
    con.keyframe_insert(data_path="offset_factor", frame=1)
    con.offset_factor = 1.0
    con.keyframe_insert(data_path="offset_factor", frame=end_frame)


def setup_camera_rig(scene: bpy.types.Scene) -> None:
    """Create drone flight path, look-at target path, and tracked 28mm camera."""
    cam_pts = [
        (180.0, 220.0, 140.0),
        (-180.0, -360.0, 150.0),
        (-350.0, -1150.0, 180.0),
        (-520.0, -1680.0, 205.0),
        (-680.0, -2400.0, 220.0),
        (-760.0, -3250.0, 155.0),
        (-520.0, -3320.0, 110.0),
    ]
    tgt_pts = [
        (0.0, -40.0, 45.0),
        (-260.0, -800.0, 20.0),
        (-396.8, -1652.8, 71.1),
        (-580.0, -2300.0, 20.0),
        (-720.0, -3100.0, 15.0),
        (-649.8, -3494.8, 20.0),
        (-649.8, -3494.8, 15.0),
    ]

    cam_curve = make_nurbs_curve(scene, "Drone_Flight_Path", cam_pts, 720)
    tgt_curve = make_nurbs_curve(scene, "Drone_LookAt_Path", tgt_pts, 720)

    cam_data = bpy.data.cameras.new("Drone_Cam")
    cam_data.lens = 28.0
    cam_data.clip_end = 25000.0
    cam_obj = bpy.data.objects.new("Drone_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    tgt_empty = bpy.data.objects.new("Camera_Target", None)
    scene.collection.objects.link(tgt_empty)

    bind_follow_path(cam_obj, cam_curve, 720)
    bind_follow_path(tgt_empty, tgt_curve, 720)

    track = cam_obj.constraints.new("TRACK_TO")
    track.target = tgt_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"


def main() -> None:
    os.makedirs("/content/work/renders", exist_ok=True)

    if REUSE_BLEND and os.path.exists(BLEND_PATH):
        print(f"[Scene] Reusing existing blend file: {BLEND_PATH}", flush=True)
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
        scene = bpy.context.scene
        configure_render_and_color(scene)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        configure_render_and_color(scene)
        configure_world_sky(scene)
        build_gsi_terrain(scene)
        import_plateau_objs()
        if ADD_MINAMOA_PROXY:
            add_minamoa_proxy()
        setup_camera_rig(scene)
        scene.frame_start = 1
        scene.frame_end = 720
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    if RENDER_MODE == "KEYFRAMES":
        only_frames_env = os.environ.get("ONLY_FRAMES", "").strip()
        only_set = (
            {int(x.strip()) for x in only_frames_env.split(",") if x.strip()}
            if only_frames_env
            else None
        )
        keyframes = [
            (1, "cut1_start.png"),
            (240, "cut1_end.png"),
            (241, "cut2_start.png"),
            (480, "cut2_end.png"),
            (481, "cut3_start.png"),
            (720, "cut3_end.png"),
        ]
        for fnum, fname in keyframes:
            if only_set is not None and fnum not in only_set:
                continue
            scene.frame_set(fnum)
            scene.render.filepath = f"/content/work/renders/{fname}"
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {fname}", flush=True)
    else:
        scene.render.filepath = "/content/work/renders/frame_"
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
