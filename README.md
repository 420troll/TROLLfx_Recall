# TROLLfx RECALL

Retrospective stereo looper and loop exchange for live jams. First target is Akai Force, followed by standalone MPC.

## Developer prototype 0.1

The portable C++17 reference engine captures the last 1, 2, 4 or 8 completed bars into eight independent slots. Frame zero must coincide with a downbeat. Supply 4/4 material at a fixed tempo and sample rate. A grab is an independent copy. A drop needs an empty, unlocked slot and matching timing. Playback follows the shared frame position, including after mute or undo.

Run from the repository root with a C++17 compiler and Python 3.10+.

```sh
g++ -std=c++17 -O2 -Wall -Wextra test.cpp -o /tmp/recall-test
/tmp/recall-test
python3 -m unittest -v
```

## Exchange

Use a trusted shared folder mounted on two computers or a Pi. Each musician publishes a copy into an empty numbered slot. Others can grab a local copy without touching the original. The share must support atomic hard links. Use a new folder per take.

```sh
python3 exchange.py drop /mnt/jam 3 take.wav --bpm 103 --bars 4 --by Troll
python3 exchange.py list /mnt/jam
python3 exchange.py grab /mnt/jam 3 local-copy.wav
```

Use stereo PCM16 WAVs trimmed to whole bars. The bridge is a separate desktop prototype. It does not open ports or provide clock sync. Only share audio you have permission to distribute.

## Next hardware milestone

Validate host tempo, bar position, transport jumps and background processing using the inMusic SDK. Move snapshot copying and file access off the render thread before integrating the reference engine. Add seam fades, a native control page, WAV import/export and opt-in incoming offers. Verify on Force before building for other hardware. This repository has no installable plugin yet.
