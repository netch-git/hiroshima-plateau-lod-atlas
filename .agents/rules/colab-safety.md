---
trigger: always_on
description: Enforces OAuth2 authentication, WSL2 execution, timeout protection, BOM-free script delivery, connection recovery, and guaranteed Colab VM shutdown.
---

# Google Colab CLI Safety Rules

1. **OAuth2 Only (Zero-GCP)**: Always specify `--auth=oauth2` BEFORE the subcommand (e.g., `colab --auth=oauth2 new -s hiroshima --gpu L4`). Never rely on implicit defaults and never request GCP ADC setup, billing accounts, or API keys.
2. **WSL2 Execution Only**: On Windows hosts, NEVER execute `colab` on native Windows (`termios` crash). Always run all `colab` commands inside WSL2 Ubuntu with working directory `~/hiroshima-drone-flow`.
3. **Zero Idle Timeout on Long Tasks**: Always pass `--timeout 0` to `colab --auth=oauth2 exec` for long-running tasks (Blender install, PLATEAU download, `nusamai` conversion, Cycles rendering) to prevent the default 30-second no-output timeout.
4. **No PowerShell Pipes**: NEVER pipe commands directly from PowerShell into `colab exec` (causes UTF-8 BOM `U+FEFF` `SyntaxError` or nested quoting bugs). Always write BOM-free UTF-8 (LF) `.py` files in WSL `~/hiroshima-drone-flow/scripts/` and execute via `colab --auth=oauth2 exec -s <name> --timeout 0 -f scripts/<script.py>`.
5. **Explicit Session Naming & GPU Fallback**: Always name sessions explicitly using `-s hiroshima` (or `-s hiroshima-t4` on fallback). Request `--gpu L4` first; if allocation fails with `HTTP 412` or exhibits instability, fall back to `--gpu T4`. NEVER request `H100` (unsupported on Google AI Pro).
6. **Connection Loss Recovery**: On `RuntimeError: Connection was lost.`, STOP immediately without continuing subsequent steps, run `colab --auth=oauth2 stop -s <old>`, recreate a fresh session (prefer `--gpu T4` if L4 was unstable), and pass `scripts/test_ok.py` (`print("OK")`) before resuming. If it persists on fresh sessions, run `uv tool upgrade google-colab-cli` inside WSL2.
7. **Zero Idle Waste (`colab stop` guarantee)**: Colab GPUs consume Compute Units even when idle. Always run `colab --auth=oauth2 stop -s <session>` unconditionally at the end of Phase 1 (even on errors), and verify with `colab --auth=oauth2 sessions` that zero sessions remain active.
8. **Network Diagnostics**: If `colab usage` succeeds but `colab new` fails, report a possible egress proxy POST block and advise running on a direct connection. If WSL2 HTTPS calls time out (`SSL_ERROR_SYSCALL`), confirm `%USERPROFILE%\.wslconfig` has `networkingMode=mirrored`.
