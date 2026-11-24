---
name: google-flow-producer
description: Automates two-stage Google Flow (Omni 1.2 Flash) video generation (Draft 360p -> 720p upscale, then Production 720p -> 1080p upscale), conversational refinement, and Google Vids or FFmpeg final assembly via Antigravity Browser Agent. Use after the 6 Hiroshima Blender keyframes pass Gate 1 review.
---

# Google Flow Producer Skill (Pattern B)

## Prerequisites
- **Gate 1 Approved**: `./keyframes/cut1_start.png` through `./keyframes/cut3_end.png` exist and have passed human visual review.
- **Stage Selection**: Default to two-stage verification:
  1. **Draft Mode (30 credits total)**: `360p × 10秒 × 3 cuts (x1)` = 10 cr/clip (fits inside the daily 50-credit limit), followed by `720p アップスケール済み` (0 cr).
  2. **Production Mode (90 credits total)**: Once Draft motion passes inspection, run `720p × 10秒 × 3 cuts (x1)` = 30 cr/clip, followed by `1080p` upscale (0 cr).

## Execution Steps
1. **Launch Browser & Sign-In (`[HUMAN_GATE 2a]`)**:
   - Open `https://flow.google.com/` via Browser Agent (Separate Chrome Profile).
   - If the login screen appears, **STOP & WAIT** for the user to sign in manually with their Google AI Pro personal `@gmail.com` account.
   - Once signed in, create a new project（「新しいプロジェクト」）.
2. **Configure Model & Cost Controls**:
   - Open prompt settings (bottom-right of the prompt box), select「動画」and「素材」, and set:
     - **Model**: `Omni 1.2 Flash`
     - **Duration**: `10秒` (strictly capped at 10s for 0-credit upscaling and normal credit rate)
     - **Resolution**: `360p` (Draft) or `720p` (Production)
     - **Output Count**: Switch from default `x2` to **`x1`** (critical to prevent 2× credit burn).
3. **Per-Cut Generation Loop (`cut1`, `cut2`, `cut3` from `resources/cut_prompts.json`)**:
   - **Manual Upload (`[HUMAN_GATE 2b]`)**: Click `＋` →「アップロード」to open the upload panel. Because Browser Agent `setInputFiles` is blocked by `NAVIGATION_NEEDS_PERMISSION`, **STOP & WAIT** and instruct the user to select the cut's start and end PNG files manually via「メディアをアップロード」.
   - **Rights Confirmation (`[HUMAN_GATE 2c]`)**: If Google Flow displays the asset rights confirmation dialog（「使用権の確認」）, **STOP & WAIT** for the user to confirm.
   - **Attach Frames & Prompt**: Open the `︙` menu on both uploaded frames →「プロンプトに追加」(start frame first, end frame second). Enter the corresponding `prompt` from `resources/cut_prompts.json`.
   - **Pre-Generation Credit Gate (`[HUMAN_GATE 2d]`)**: Display the active configuration (`Omni 1.2 Flash`, resolution, `10秒`, `x1`) and estimated credit cost (`10 cr` Draft / `30 cr` Production) and **STOP & WAIT** for user approval before submitting.
   - **Pace Naturally**: Allow natural human-like pauses between cuts; never burst rapid retries. (If a generation fails, credits auto-refund within 1 hour.)
   - **Inspect & Refine**: Preview the generated clip. If minor lighting/color tweaks are needed, click the clip thumbnail and use conversational refinement instead of regenerating from scratch.
   - **0-Credit Upscale & Download**:
     - For `360p` Draft clips: open「その他のオプション → ダウンロード」and select **`720p アップスケール済み`** (0 credits; `1080p` is not shown for `360p` sources in current UI). Save to `./clips/cut{N}_draft_720p.mp4`.
     - For `720p` Production clips: apply **`1080p`** upscale (0 credits) and download to `./clips/cut{N}_1080p.mp4`.

## Final Assembly Decision Tree
- **Option 1 — Primary (Google Vids: `https://vids.new/`)**:
  1. Open `https://vids.new/` in Browser Agent (16:9 landscape).
  2. Import the 3 clips (`cut1_1080p.mp4`..`cut3_1080p.mp4` or Draft clips) as Scenes 1–3.
  3. Add Japanese AI narration and a mandatory closing attribution end-card using the templates in `resources/cut_prompts.json` (`attribution_credits`).
  4. Export MP4 to `./dist/hiroshima_drone_vids_1080p.mp4` (or `..._draft_720p.mp4`).
- **Option 2 — Fallback (Local WSL `ffmpeg`)**:
  - Run local `ffmpeg` with 0.5s crossfade transitions and burned-in/appended attribution card:
    ```bash
    ffmpeg -y \
      -i ./clips/cut1_1080p.mp4 -i ./clips/cut2_1080p.mp4 -i ./clips/cut3_1080p.mp4 \
      -filter_complex \
      "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=9.5[v01]; \
       [v01][2:v]xfade=transition=fade:duration=0.5:offset=19.0[vout]" \
      -map "[vout]" -c:v libx264 -crf 18 -pix_fmt yuv420p \
      ./dist/hiroshima_drone_1080p.mp4
    ```
- **Gate 3 Final Review**: Present the final video path in `./dist/`, credit consumption summary, and attribution verification checklist to the user.
