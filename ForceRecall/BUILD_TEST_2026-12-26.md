# Recall 0.1.1 — build and deployment receipt (2026-12-26)

- Source: `f136068` on `chatgpt/force-recall-clock-v01`; no DSP or UI source changed in this build.
- SDK: official inMusic MPC Plugin Builder 1.2, commit `0e1866d2bb7d7527b4a1bde532aa754516bd0544`.
- Target observed: original Akai Force (ARMv7, 32-bit), MPC OS 3.11.0.12.
- Plugin UID TRc1, stereo insert, 4 parameters, 1 default program, 1 touch page with Q-Link mapping.
- Workstation build: original SDK Zig virtual environment was broken (missing pip); existing working Zig 0.17.1 at `$HOME/.local/share/trollfx-zig/py/ziglang/zig` supplied via ZIG. No toolchain install or tracked SDK change was needed.
- Reference C++ test and all four Python exchange unit tests passed.
- Transport test passed hold, quantized launch, ring wrap, in-place stereo, repeats and missing PPQ (multiple block sizes, 44.1/48 kHz).
- SDK validator: 0 errors, 0 warnings. Both ARM binaries verified. Host simulator: 20 passed, 0 warnings, 0 failures; desktop CPU timing is not a device benchmark.
- Preview tool: 0 problems. TUI preview visually inspected, a basic four-control cyan page. Build previews in `ForceRecall/build/preview/`.
- ARM32 SHA256: `8262e431f215cbba577f84087c1fe94af04acde5f12f22597251c6376bd28b83`
- ARM64 SHA256: `68133769e659ef959045d176bed1ea1e21c5730b0affb59dc2ccad08b87381d9`
- Workstation checkout: `~/TROLLfx_Recall-clock-build` (WSL), package under `ForceRecall/build/TROLLfx - VST - Recall`.
- Official SDK add installed to `/media/az01-internal-sd/VST2 Plugins/TROLLfx - VST - Recall`; all nine files matched, subsequent plugin listing showed Recall 0.1.1. No other plugin was replaced. No restart was performed to protect unsaved projects.

## Next hardware test

Save the current project and restart Force to rescan; external plugin support and enhancements must be enabled. Use a fresh 4/4 project, internal sync, 103 BPM, with a monitored audio track and adequate headroom. Set Bars=1, Direct=50%, Loop=50%, Hold=Off. Let two full bars pass, then switch Hold on during the next bar. The last completed bar should repeat starting at the following downbeat. Try Direct=0 after capture to isolate the repeat. Switch Hold off to reset. Repeat with four bars. Verify audio, timing, UI/Q-Links, project reload and stable operation. Then test host Link as described in README.

Pending: host rescan, audible hardware and Link test. Strict transport tolerance may reset in response to tempo drift, stop or seek. Loop audio not persisted, only one loop per instance, no readiness indicator, no automatic network exchange; default Direct + Loop may clip with strong inputs, so leave headroom or reduce levels. No claim of live hardware audio success yet.
