---
name: hiroshima-blender-pipeline
description: Provisions a Google Colab GPU runtime via OAuth2 inside WSL2, downloads and converts 28 Hiroshima PLATEAU CityGML meshes into EPSG:6671 OBJ, builds GSI terrain, and renders 6 December-sunset drone keyframes in Blender 5.2 LTS. Use when generating or re-rendering Hiroshima 3D keyframes or executing Pure-Blender fallback.
---

# Hiroshima Blender Pipeline Skill

## Purpose
Executes the 3D geospatial construction and headless Blender 5.2.4 LTS rendering pipeline on Google Colab (L4 GPU, with T4 fallback) from WSL2 (`~/hiroshima-drone-flow`) to produce 6 geographically accurate 720p keyframes (`keyframes/cut1_start.png` .. `keyframes/cut3_end.png`) for Google Flow.

## Bundled Scripts (Run as Black Boxes via `exec -f`)
Located in `.agents/skills/hiroshima-blender-pipeline/scripts/` and mirrored in WSL `~/hiroshima-drone-flow/scripts/`:
- `scripts/test_ok.py`: Minimal `print("OK")` smoke test to verify Colab kernel liveness before running heavy jobs.
- `scripts/setup_data.py`: Installs Blender 5.2.4 LTS, proven X11/GL headless libraries, `ffmpeg`, Python GIS dependencies, and `nusamai` CLI (using `NUSAMAI_RELEASE_URL`).
- `scripts/download_plateau.py`: Downloads the Hiroshima 2024 PLATEAU CityGML ZIP (from `PLATEAU_ZIP_URL`) and extracts the 28 target 3rd-order meshes (`51324326`–`51324389`) plus required codelists and textures into `/content/work/raw_gml`.
- `scripts/convert_plateau.py`: Filters the 28 target 3rd-order meshes (`udx/bldg`, `udx/brid`) and converts CityGML to textured EPSG:6671 OBJ via `nusamai`.
- `scripts/build_and_render.py`: Fetches GSI `dem5a_png` (with `dem5b_png` → `dem_png` fallback) and `seamlessphoto`, shifts PLATEAU OBJ to JR Hiroshima Station origin, optionally adds the `Minamoa_Proxy_2025` glass facade (`ADD_MINAMOA_PROXY`), applies Dec 15 16:30 JST sunset lighting, and renders 6 keyframes (`RENDER_MODE=KEYFRAMES`) or 720 frames (`RENDER_MODE=FULL_ANIM`).
- `scripts/run_render.py`: Runs `blender -b -P /content/work/build_and_render.py`, streams output live, passes `RENDER_MODE` / `ADD_MINAMOA_PROXY`, and verifies PNG outputs.

## Decision Tree & Execution Flow
1. **Verify Colab Balance & Active Sessions (WSL2)**:
   - Run `colab --auth=oauth2 sessions` and `colab --auth=oauth2 usage`.
   - If balance is `0 CU` → **STOP** and ask the user to confirm Google AI Pro reflection on their personal `@gmail.com` account.
   - If balance `> 0 CU` → Proceed to Step 2.
2. **Verify Data & Binary URLs**:
   - Check if `PLATEAU_ZIP_URL` (Hiroshima 2024 CityGML ZIP) and `NUSAMAI_RELEASE_URL` (latest Linux x86_64 `nusamai` release binary) are known.
   - If missing → Use Browser Agent to inspect `https://www.geospatial.jp/ckan/dataset/plateau-34100-hiroshima-shi-2024` and `https://github.com/Project-PLATEAU/PLATEAU-GIS-Converter/releases`, then present the discovered URLs for user approval before downloading.
3. **Allocate GPU Session & Smoke Test**:
   - Run `colab --auth=oauth2 new -s hiroshima --gpu L4`.
   - On `HTTP 412` or `RuntimeError: Connection was lost.`, stop the failed session (`colab --auth=oauth2 stop -s hiroshima`) and recreate with `--gpu T4` (e.g., `-s hiroshima-t4`).
   - Run `colab --auth=oauth2 exec -s <session> -f scripts/test_ok.py` and confirm `OK` output before heavy tasks.
4. **Execute Remote Pipeline (Always `--timeout 0`)**:
   - All commands run inside `~/hiroshima-drone-flow` in WSL2 (`--timeout 0` mandatory on long steps, NEVER pipe from PowerShell):
     1. `colab --auth=oauth2 exec -s <session> --timeout 0 --env NUSAMAI_RELEASE_URL=<url> -f scripts/setup_data.py`
     2. `colab --auth=oauth2 exec -s <session> --timeout 0 --env PLATEAU_ZIP_URL=<url> -f scripts/download_plateau.py`
     3. `colab --auth=oauth2 exec -s <session> --timeout 0 -f scripts/convert_plateau.py`
     4. `colab --auth=oauth2 upload -s <session> scripts/build_and_render.py /content/work/build_and_render.py`
     5. `colab --auth=oauth2 exec -s <session> --timeout 0 -f scripts/run_render.py`
   - **Connection Loss Rule**: If `RuntimeError: Connection was lost.` occurs at any point, **STOP immediately** without proceeding, run `colab --auth=oauth2 stop -s <session>`, recreate a fresh session (switch to `--gpu T4` if L4 failed), pass `scripts/test_ok.py`, and resume.
5. **Download Deliverables**:
   - Download all 6 PNGs (`cut1_start.png`, `cut1_end.png`, `cut2_start.png`, `cut2_end.png`, `cut3_start.png`, `cut3_end.png`) from `/content/work/renders/` into WSL `./keyframes/` and copy them to Windows `./hiroshima-drone-flow/keyframes/`.
6. **MANDATORY CLEANUP (`ALWAYS`, even on failure)**:
   - Run `colab --auth=oauth2 stop -s <session>`.
   - Run `colab --auth=oauth2 sessions` and verify **0 active sessions** remain.
7. **Gate 1 Visual Review**:
   - Present all 6 keyframe PNGs in a Walkthrough Artifact and **STOP** for human visual review (Gate 1) before starting Google Flow.

## Pure-Blender Fallback (If Google Flow Credits Are Exhausted)
- Set `RENDER_MODE=FULL_ANIM` when running `scripts/run_render.py` to render all 720 frames (`frame_0001.png`..`frame_0720.png`) directly in Cycles, and encode at 24 fps with `ffmpeg` into `./dist/hiroshima_drone_pure_blender.mp4`.
