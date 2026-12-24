# TROLLfx Recall 0.1.1 • Force clock prototype

This is the standalone SDK stereo insert experiment. One instance can hold one stereo loop. The eight-slot desktop reference model and SSH exchange bench remain separate. No audio leaves the device through this insert. No file import, automatic remote launch, time stretching or saved loop audio yet.

## Playing the insert

1. Use an empty test project, steady 4/4, 60–240 BPM, no arrangement cycle or seeks. Start playback on beat one. Use a monitored input or a track with enough headroom for dry plus wet.
2. Set **Bars** to 1, 2, 4 or 8. Keep **Hold** off. Let at least that many whole bars pass. Play a short identifiable sound you own in the last bar.
3. Turn **Hold** on partway through the following bar. The effect freezes the last N completed bars and launches at the *next* bar line. Example at four bars, tap during bar 5 to keep bars 1–4 and start on bar 6. The partial bar stays out. **Loop** controls the repeat volume. **Direct** controls live input. Defaults are 50% loop and 100% direct. Both can sum above full scale.
4. Turn Hold off to discard and refill. If engaged too early, switch off and wait again. There is no ready indicator yet. Release and transport resets may cut active audio abruptly.

The stereo ring holds 36 seconds plus guard frames, about 13.2 MiB at 48 kHz. Hold pins a region without copying it. Processing uses no file I/O, locks or heap allocations. Each repeat uses the host beat position and independent rounding. A 64-sample taper at each end reduces seam clicks.

## Clock contract and limits

The pinned [inMusic 1.2 header](https://github.com/inmusic-software/mpc-plugin-builder-sdk/blob/0e1866d2bb7d7527b4a1bde532aa754516bd0544/framework/mpc_plugin.h) exposes transport validity, playing, tempo and quarter-note position (PPQ). The wrapper has no separate validity flags for the bar start and time signature fields. The prototype assumes PPQ zero on a 4/4 downbeat. An absent signature may look like 4/4.

A stopped host, invalid clock, reported non-4/4, PPQ jump over two samples or tempo movement of 0.0001 BPM or more resets the window and leaves the direct path. Toggle Hold off to re-arm. These tight thresholds deliberately expose clock instability. Real Link tempo corrections or cycling may require a more tolerant clock tracker. A silent loop alone cannot diagnose which condition occurred.

## PC and Force test order

- First test with Force internal sync. Check 1 and 4 bars at 103 BPM. One bar is 2.330097 seconds, four are 9.320388. Verify the first downbeat and compare phase after 32 repeats.
- Connect Live and Force on the same LAN. Follow [Akai Link setup](https://support.akaipro.com/en/support/solutions/articles/69000814493) and [Live sync settings](https://www.ableton.com/en/manual/synchronizing-with-link-tempo-follower-and-midi/). Select Ableton Link on Force, enable Link in Live, use one-bar launch quantization, verify peer count, start each transport and repeat the same test. Check optional Start Stop Sync separately. Do not send a second MIDI clock at the same time.
- Feed Force output into a spare interface input and record the returns in Live with monitoring off to prevent feedback. Compare transient positions against the Live grid at the beginning and end. A steady offset and a growing offset are different problems. Note interface latency, firmware, sample rate, BPM and whether Hold dropped out. Repeat with clock changes and a stop as negative tests.

## Network plan

Use Link in the hosts for tempo and phase. A second Link peer inside the effect would add a separate timeline. [Link phase](https://ableton.github.io/link/) does not establish a common song bar number. Four-beat alignment alone cannot establish the same first bar of a four-bar phrase.

Use the PC bench for completed WAVs and manifests over SSH. The SDK's discovery and remote installation utilities do not establish runtime socket support inside a plugin. Force Link Audio support is unverified. Keep network work off the render thread. No additional daemon is required for manual transfers.

Future automatic exchange needs an independently tested Force-side loader. Stage and validate the whole file off-thread, check permissions, slot revision, hash, sample rate, duration and tempo, then pass a prepared buffer to the audio callback. Agree on a shared phrase origin and future launch boundary after both peers are ready. If late, defer together. Never start on packet arrival. Preserve locked slots and keep local playback running through a lost connection.

## Build on the existing WSL workstation

Use the [Spatial Studio SDK branch](https://github.com/420troll/TROLLfx-Spatial-Studio/tree/chatgpt/doppler-orbit-sdk-v01/official-sdk) and its shared workflow. From the RECALL repository root, with both repositories checked out as siblings and Spatial Studio on that branch, run

```bash
set -e
SDK=/mnt/c/Users/Gamer/mpc-plugin-builder-sdk-1.2
test "$(git -C "$SDK" rev-parse HEAD)" = 0e1866d2bb7d7527b4a1bde532aa754516bd0544
g++ -std=c++17 -O2 -I"$SDK/framework" test_transport.cpp -o /tmp/recall-transport
/tmp/recall-transport
project="$PWD/ForceRecall"
(cd ../TROLLfx-Spatial-Studio && python3 official-sdk/build_force.py "$project" --sdk "$SDK")
"$SDK/.sdk-tools/host_sim" "$project/build/native/recall.so" test --playing
```

Expect a complete package under `ForceRecall/build/TROLLfx - VST - Recall`, UID TRc1. Build both ARM targets and verify skins and manifests. Force loads ARM32. Native tests do not validate standalone compatibility. Use compatible firmware with external plugins enabled. Keep installation separate, verify the active plugin library first and avoid automatic drive selection.
