---
trigger: model_decision
description: Governs Google Flow credit budgeting, 10-second clip limits, output count x1 switching, 0-credit upscaling limits, and mandatory HITL approval gates before browser actions.
---

# Google Flow (Pattern B) Credit & HITL Guardrails

1. **Strict 10-Second Cap**: Every generated clip in Google Flow MUST be configured to `10秒` (never `11–15秒`) to avoid doubled per-second credit rates and to qualify for 0-credit upscaling.
2. **Output Count Check (`x1` Enforcement)**: The Google Flow UI may default to `x2` (generating 2 clips per prompt and doubling credit cost). Always verify and switch output count to **`x1`** before generating.
3. **Two-Stage Tiered Workflow (Verified UI Behavior)**:
   - **Stage 1 — Draft Mode (30 credits total)**: `360p × 10秒 × 3 cuts (x1)` = 10 cr/clip (fits inside the daily 50-credit allowance). Apply **`720p アップスケール済み` (0 credits)** to verify motion and composition. *(Note: On real UI as of 2026-11-24, `360p` clips offer `270p GIF`, `360p 元のサイズ`, and `720p アップスケール済み`—`1080p` is not shown for `360p` sources.)*
   - **Stage 2 — Production Mode (90 credits total)**: Once Draft motion passes inspection, run `720p × 10秒 × 3 cuts (x1)` = 30 cr/clip (9.0% of monthly 1,000 AI Pro credits) and apply `1080p` upscale (0 credits).
4. **Mandatory Human-in-the-Loop (HITL) Gates**:
   - **Gate 2a (Login)**: PAUSE and ask the user to sign in manually to `https://flow.google.com/` on the Separate Chrome Profile if unauthenticated.
   - **Gate 2b (Manual File Upload)**: Browser Agent `setInputFiles` on `https://flow.google.com/` is blocked by `NAVIGATION_NEEDS_PERMISSION`. Open the upload panel (`＋` → `アップロード`) and PAUSE so the user can manually select the PNG files via「メディアをアップロード」.
   - **Gate 2c (Rights Confirmation)**: PAUSE whenever Google Flow displays the asset rights confirmation dialog（「使用権の確認」）and let the user confirm.
   - **Gate 2d (Pre-Generation Cost Approval)**: Display the exact settings (`Omni 1.2 Flash`, resolution, `10秒`, `x1`) and estimated credit cost before clicking Generate, and wait for user approval.
5. **Network & Pacing**: Ensure VPN/proxy is disabled to avoid Flow "Unusual Activity" blocks. Pace actions naturally (no rapid automated retries); failed generations auto-refund within 1 hour.
