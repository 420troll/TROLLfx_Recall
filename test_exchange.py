import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

import exchange as ex


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.src = self.path / "take.wav"
        with wave.open(str(self.src), "wb") as w:
            w.setparams((2, 2, 44100, 0, "NONE", ""))
            w.writeframes(bytes(88200 * 4))

    def check_room(self, room):
        m = ex.drop(room, 3, self.src, 120, 1, "PC")
        self.assertEqual(ex.metadata(room, 3), m)
        self.assertIsNone(ex.metadata(room, 1))
        dest = self.path / "copy.wav"
        ex.grab(room, 3, dest)
        self.assertEqual(dest.read_bytes(), self.src.read_bytes())
        with self.assertRaises(FileExistsError):
            ex.grab(room, 3, dest)
        with self.assertRaises((FileExistsError, RuntimeError)):
            ex.drop(room, 3, self.src, 120, 1, "Other")
        with self.assertRaises(ValueError):
            ex.drop(room, 1, self.src, 103, 1, "Other")

    def test_folder(self):
        room = ex.Folder(self.path)
        self.check_room(room)
        (Path(room.root) / "send-4.wav").write_bytes(self.src.read_bytes())
        if isinstance(room, ex.Folder):
            ex.collect(room, 4, self.path / "from-force.wav", 120, 1)
        damaged = self.path / "slot-3" / "loop.wav"
        damaged.write_bytes(self.src.read_bytes()[:-1] + b'x')
        with self.assertRaises(ValueError):
            ex.grab(room, 3, self.path / "bad.wav")

    def test_mock_force_shell(self):
        # Run the remote POSIX commands in a disposable directory on Linux.
        import shutil
        if not shutil.which("sh") or not self.path.is_absolute() or self.path.drive:
            self.skipTest("POSIX shell test")
        run = subprocess.run
        def fake(args, **kwargs):
            cmd = args[-1]
            if cmd.startswith("grep "):
                return subprocess.CompletedProcess(args, 0, b"", b"")
            return run(["sh", "-c", cmd], **kwargs)
        with patch.object(ex, "MOUNT", str(self.path)), patch.object(subprocess, "run", fake):
            room = ex.Force("akai-force", "bench")
            with contextlib.redirect_stdout(io.StringIO()):
                room.probe()
            self.assertFalse(list(Path(room.root).iterdir()))
            self.check_room(room)
            (Path(room.root) / "send-4.wav").write_bytes(self.src.read_bytes())
            if isinstance(room, ex.Force):
                ex.collect(room, 4, self.path / "from-force.wav", 120, 1)

    def test_unsafe_names(self):
        for name in ("../temp", "a;id", "", "room/sub"):
            with self.assertRaises(ValueError):
                ex.Force("akai-force", name)

    def test_retrospective(self):
        import struct
        bpm, rate = 103, 48000
        def boundary(i):
            return round(i * rate * 240 / bpm)
        with wave.open(str(self.src), "wb") as w:
            w.setparams((2, 2, rate, 0, "NONE", ""))
            for bar in range(7):
                w.writeframesraw(struct.pack("<hh", bar, -bar) * (boundary(bar+1)-boundary(bar)))
            w.writeframesraw(bytes(4000))
        for back in (0, 1, 3):
            data, start = ex.recent(self.src, bpm, 4, back)
            self.assertEqual(start, boundary(3-back))
            with wave.open(io.BytesIO(data)) as w:
                self.assertEqual(w.readframes(1), struct.pack("<hh", 3-back, back-3))
                self.assertEqual(w.getnframes(), boundary(7-back)-start)
        with self.assertRaises(ValueError):
            ex.recent(self.src, bpm, 8)
        room = ex.Folder(self.path)
        meta = ex.drop(room, 2, self.src, bpm, 4, "PC", back=1)
        self.assertEqual(meta["first_frame"], boundary(2))
        ex.grab(room, 2, self.path / "extracted.wav")
