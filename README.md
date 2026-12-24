# TROLLfx RECALL

**Force development** — [Clocked stereo insert, build instructions and PC ↔ Force Link test](ForceRecall/README.md). This experimental insert holds one loop. The PC exchange bench below handles file transfer separately.

Retrospective stereo looper and loop exchange for live jams. First target is Akai Force, followed by standalone MPC.

## Start here on Windows

Use Python 3.10+ with Tk and the Windows OpenSSH client. No pip packages needed.

```powershell
git clone https://github.com/420troll/TROLLfx_Recall.git
cd TROLLfx_Recall
py bench.py
```

1. Use the existing trusted SSH alias for your Force. **Probe** checks SSD250g, sends a silent WAV and verifies the returned bytes. A missing mount or unrecognized host key stops the test.
2. **Refresh** reads the eight published slots. Select one and click **Drop** to choose your own stereo PCM16 WAV. Match the recording tempo and set 1, 2, 4 or 8 bars. Every drop reserves a new slot. Use another room for a fresh bank.
3. With **Extract complete bars** enabled, the recording must start on beat one in 4/4. **Bars back** 0 takes the last completed bars and skips any partial tail. Set 1 to skip one more bar. No tempo detection or stretching is applied. Uncheck extraction to transfer an already trimmed loop byte-for-byte.
4. Load the WAV manually on the Force. **Grab** copies a published loop to a new PC filename. **Collect** retrieves a Force export named send-N.wav as described below. Check BPM and length for Collect.
5. For a PC-only test, the command below extracts four complete bars from a longer recording into a local folder. Add `--force akai-force` before `drop` to use the Force instead.

```powershell
py exchange.py drop bench 2 jam.wav --bpm 103 --bars 4 --back 0 --by PC
```

This is a transfer and editing bench. The live Force insert, remote launch and clock sync remain future work.

## Developer prototype 0.1

The portable C++17 reference engine captures the last 1, 2, 4 or 8 completed bars into eight independent slots. Frame zero must coincide with a downbeat. Supply 4/4 material at a fixed tempo and sample rate. A grab is an independent copy. A drop needs an empty, unlocked slot and matching timing. Playback follows the shared frame position, including after mute or undo.

Run from the repository root with a C++17 compiler and Python 3.10+.

```sh
g++ -std=c++17 -O2 -Wall -Wextra test.cpp -o /tmp/recall-test
/tmp/recall-test
python3 -m unittest -v
```

## Exchange

Use a trusted shared folder mounted on two computers or a Pi. Each musician publishes a copy into an empty numbered slot. Others can grab a local copy without touching the original. The share must support exclusive directory creation. Use a new folder per take.

```sh
python3 exchange.py drop /mnt/jam 3 take.wav --bpm 103 --bars 4 --by Troll
python3 exchange.py list /mnt/jam
python3 exchange.py grab /mnt/jam 3 local-copy.wav
```

Use stereo PCM16 WAVs trimmed to whole bars. The bridge is a separate desktop prototype. It does not open ports or provide clock sync. Only share audio you have permission to distribute.

## Next hardware milestone

Validate host tempo, bar position, transport jumps and background processing using the inMusic SDK. Move snapshot copying and file access off the render thread before integrating the reference engine. Add seam fades, a native control page, WAV import/export and opt-in incoming offers. Verify on Force before building for other hardware. This repository has no installable plugin yet.

## Windows PC ↔ Akai Force bench test

Use your existing verified OpenSSH alias `akai-force` on Windows with noninteractive authentication. The Force must already have SSH available and SSD250g mounted at `/media/SSD250g`. No SD card, Pi, Python on the Force or plugin installation needed. The tool checks the mount and refuses fallback storage. It never changes receiver, SSH or firmware settings.

```powershell
py exchange.py --force akai-force probe bench
py exchange.py --force akai-force drop bench 3 take.wav --bpm 103 --bars 4 --by PC
py exchange.py --force akai-force list bench
py exchange.py --force akai-force grab bench 3 returned.wav
Get-FileHash take.wav,returned.wav
```

Probe writes one second of digital silence, reads it back, compares every byte and removes its temporary file. It leaves the room folder. Use your own audio for drop. Browse SSD250g → TROLLfx_Recall → bench → slot-3 → loop.wav on Force and load it manually. Check duration, stereo image and alignment at the same tempo. The returned file should have the same hash.

To send an original take back, save a stereo PCM16 WAV from the Force into the room folder as **send-4.wav**, finish saving, then run

```powershell
py exchange.py --force akai-force collect bench 4 from-force.wav --bpm 103 --bars 4
```

Collect verifies duration and format. It preserves the source and refuses to overwrite a local file. It does not occupy a slot. Match the number in send-N.wav to the collect argument (1–8).

Slots use exclusive directory creation. Interrupted uploads can leave a reserved directory without ready.json. Start a fresh room instead of overwriting it. SHA-256 detects transfer corruption. Use trusted shares and peers only. File transfers do not launch clips, synchronize clocks or control the Force UI.
