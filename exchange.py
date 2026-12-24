"""PC side of RECALL. Eight immutable offers per room. Python 3.10+."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid
import wave

LIMIT = 32 * 1024 * 1024
MOUNT = "/media/SSD250g"


def inspect_wav(data, bpm, bars):
    if not 40 <= bpm <= 300 or bars not in (1, 2, 4, 8):
        raise ValueError("Expected 40–300 BPM and 1, 2, 4 or 8 bars")
    with wave.open(io.BytesIO(data)) as w:
        rate, frames = w.getframerate(), w.getnframes()
        if (w.getnchannels(), w.getsampwidth(), w.getcomptype()) != (2, 2, "NONE"):
            raise ValueError("Use stereo PCM16 WAV")
        if not 8000 <= rate <= 96000 or abs(frames - rate * 240 * bars / bpm) > 1:
            raise ValueError("WAV length must match whole 4/4 bars within one frame")
        if len(w.readframes(frames)) != frames * 4:
            raise ValueError("Truncated WAV")
    return dict(rate=rate, frames=frames, bpm=bpm, bars=bars,
                sha256=hashlib.sha256(data).hexdigest())


def slot_name(slot):
    if slot not in range(1, 9):
        raise ValueError("Use slot 1 through 8")
    return f"slot-{slot}"


class Folder:
    def __init__(self, root):
        self.root = Path(root)

    def publish(self, key, data, meta):
        target = self.root / key
        target.mkdir(parents=True, exist_ok=False)
        (target / "loop.wav").write_bytes(data)
        (target / "ready.json").write_bytes(meta)

    def read(self, key, name, limit):
        try:
            with (self.root / key / name).open("rb") as f:
                return f.read(limit + 1)
        except FileNotFoundError:
            return b""


class Force:
    """Use the existing OpenSSH configuration. No shell on the PC."""
    def __init__(self, host, room):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}", host):
            raise ValueError("Expected an SSH host alias")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", room):
            raise ValueError("Use a short alphanumeric room name, dash or underscore")
        self.host = host
        self.root = f"{MOUNT}/TROLLfx_Recall/{room}"
        self.run(f"grep -q ' {MOUNT} ' /proc/mounts || exit 42")

    def run(self, command, data=b""):
        result = subprocess.run(
            ["ssh", "-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
             "-oConnectTimeout=6", self.host, command],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if result.returncode == 42:
            raise RuntimeError(f"{MOUNT} is not mounted. No fallback volume selected.")
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace") or "SSH command failed")
        return result.stdout

    def publish(self, key, data, meta):
        target = self.root + "/" + key
        self.run(f"set -e; umask 077; mkdir -p {self.root}; mkdir {target}; "
                 f"cat > {target}/loop.wav", data)
        if self.read(key, "loop.wav", LIMIT) != data:
            raise ValueError("Force readback mismatch. Slot remains unpublished")
        self.run(f"cd {target} && cat > pending && mv pending ready.json", meta)

    def read(self, key, name, limit):
        path = f"{self.root}/{key}/{name}"
        return self.run(f"if test -f {path}; then head -c {limit+1} {path}; fi")

    def probe(self):
        # A unique directory prevents overwriting existing samples.
        key = "probe-" + uuid.uuid4().hex
        target = self.root + "/" + key
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setparams((2, 2, 44100, 0, "NONE", ""))
            w.writeframes(bytes(44100 * 4))
        data = buf.getvalue()
        self.run(f"set -e; mkdir -p {self.root}; mkdir {target}")
        try:
            self.run(f"cat > {target}/probe.wav", data)
            if self.read(key, "probe.wav", LIMIT) != data:
                raise ValueError("Round trip mismatch")
        finally:
            self.run(f"rm -f {target}/probe.wav && rmdir {target}")
        print("PASS • silent stereo WAV returned byte-for-byte •", len(data), "bytes")


def recent(path, bpm, bars, back=0):
    """Read just the chosen region, even for a long PC jam. Frame 0 is beat 1."""
    if not 40 <= bpm <= 300 or bars not in (1, 2, 4, 8) or back < 0:
        raise ValueError("Invalid tempo, length or bars back")
    with wave.open(str(path), "rb") as source:
        rate = source.getframerate()
        if not 8000 <= rate <= 96000 or source.getnchannels() != 2 or source.getsampwidth() != 2:
            raise ValueError("Use stereo PCM16 WAV at 8–96 kHz")
        def boundary(bar):
            return (bar * rate * 240 + bpm // 2) // bpm
        n = source.getnframes()
        done = n * bpm // (rate * 240)
        if boundary(done + 1) <= n:
            done += 1
        last = done - back
        if last < bars:
            raise ValueError("Not enough complete bars in the source")
        first, stop = boundary(last - bars), boundary(last)
        source.setpos(first)
        pcm = source.readframes(stop - first)
        if len(pcm) != 4 * (stop - first):
            raise ValueError("Truncated source")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((2, 2, rate, 0, "NONE", ""))
        w.writeframes(pcm)
    return buf.getvalue(), first


def drop(room, slot, path, bpm, bars, by, back=None):
    selection = {}
    if back is None:
        with Path(path).open("rb") as f:
            data = f.read(LIMIT + 1)
    else:
        data, first = recent(path, bpm, bars, back)
        selection = dict(first_frame=first, bars_back=back)
    if len(data) > LIMIT or not 1 <= len(by.strip()) <= 64:
        raise ValueError("Use a file up to 32 MiB and a 1–64 character contributor")
    meta = dict(inspect_wav(data, bpm, bars), contributor=by, version=1, slot=slot, **selection)
    room.publish(slot_name(slot), data, json.dumps(meta).encode())
    return meta


def metadata(room, slot):
    raw = room.read(slot_name(slot), "ready.json", 4096)
    if len(raw) > 4096:
        raise ValueError("Oversized manifest")
    if not raw:
        return None
    meta = json.loads(raw)
    if meta["version"] != 1 or meta["slot"] != slot:
        raise ValueError("Unexpected slot or version")
    return meta


def grab(room, slot, dest):
    meta = metadata(room, slot)
    if not meta:
        raise ValueError("Empty or incomplete slot")
    data = room.read(slot_name(slot), "loop.wav", LIMIT)
    if len(data) > LIMIT:
        raise ValueError("Oversized clip")
    actual = inspect_wav(data, meta["bpm"], meta["bars"])
    if any(meta[k] != v for k, v in actual.items()):
        raise ValueError("Clip integrity check failed")
    with Path(dest).open("xb") as f:
        f.write(data)
    return meta


def collect(room, slot, dest, bpm, bars):
    slot_name(slot)
    data = room.read(".", f"send-{slot}.wav", LIMIT)
    if not data or len(data) > LIMIT:
        raise ValueError("Force export missing, empty or larger than 32 MiB")
    meta = inspect_wav(data, bpm, bars)
    with Path(dest).open("xb") as f:
        f.write(data)
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", metavar="SSH_ALIAS", help="Room is a name on SSD250g")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("probe", "list", "drop", "grab", "collect"):
        p = commands.add_parser(action)
        p.add_argument("room")
        if action in ("drop", "grab", "collect"):
            p.add_argument("slot", type=int, choices=range(1, 9))
            p.add_argument("wav")
        if action in ("drop", "collect"):
            p.add_argument("--bpm", type=int, required=True)
            p.add_argument("--bars", type=int, required=True)
        if action == "drop":
            p.add_argument("--by", required=True)
            p.add_argument("--back", type=int, help="Extract from a longer take, skipping N completed bars")
    a = parser.parse_args()
    room = Force(a.force, a.room) if a.force else Folder(a.room)
    if a.action == "probe":
        if not a.force:
            parser.error("probe requires --force SSH_ALIAS before probe")
        room.probe()
    elif a.action == "collect":
        print(json.dumps(collect(room, a.slot, a.wav, a.bpm, a.bars)))
    elif a.action == "list":
        for i in range(1, 9):
            print(i, json.dumps(metadata(room, i) or "available or pending"))
    elif a.action == "drop":
        print(json.dumps(drop(room, a.slot, a.wav, a.bpm, a.bars, a.by, a.back)))
    else:
        print(json.dumps(grab(room, a.slot, a.wav)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError,
            RuntimeError, EOFError, wave.Error) as exc:
        sys.exit(f"RECALL: {exc}")
