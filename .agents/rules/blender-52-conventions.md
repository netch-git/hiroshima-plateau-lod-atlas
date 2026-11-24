---
trigger: glob
description: Enforces Blender 5.2 LTS headless Cycles (OPTIX -> CUDA -> CPU fallback), physical sky API, AgX color management, coordinate shift, and proven X11/GL libraries in Python scripts.
globs: "*.py"
---

# Blender 5.2 LTS Headless Python Conventions

1. **Sky Texture API (Blender 5.0+ Breaking Change)**:
   - NEVER use `sky_type = 'NISHITA'` or `dust_density`.
   - ALWAYS use `sky_type = 'MULTIPLE_SCATTERING'` and `aerosol_density`.
2. **Solar Axis Mapping**:
   - In Blender 5.2 `MULTIPLE_SCATTERING`, `sun_rotation = 0` points toward `+Y` (North) and `90°` toward `+X` (East). Keep city coordinates aligned to `+X = East, +Y = North, +Z = Up` and pass geographic azimuth `237.51°` in radians directly to `sun_rotation`.
3. **Color Management**:
   - Use `view_transform = 'AgX'`, `look = 'AgX - Punchy'`, and `exposure = -2.8` instead of artificially crushing sky strength.
4. **Headless Render Engine & GPU Auto-Fallback**:
   - NEVER invoke `-E BLENDER_EEVEE` in headless Colab Linux environments.
   - ALWAYS use `CYCLES` with `OPTIX` → `CUDA` → `CPU` automatic fallback and `OPENIMAGEDENOISE`.
5. **Coordinate Origin Shift & Clip Range**:
   - Subtract JR Hiroshima Station EPSG:6671 coordinates (`ORIGIN_E = 28387.7`, `ORIGIN_N = -177702.8`) when importing unshifted vertices (`|x|` or `|y| > 10000.0`) to prevent floating-point jitter, and keep `cam_data.clip_end = 25000.0`.
6. **Headless Linux System Libraries**:
   - Ensure `libx11-6`, `libxi6`, `libxxf86vm1`, `libxfixes3`, `libxrender1`, `libxkbcommon0`, `libsm6`, `libice6`, `libgl1`, and `libegl1` are installed alongside Blender 5.2.4 LTS on Colab VM.
