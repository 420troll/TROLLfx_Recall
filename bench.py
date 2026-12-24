"""RECALL Exchange • Windows PC to Force file bench."""
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import exchange


def main():
    root = tk.Tk()
    root.title("TROLLfx  /  RECALL   •   PC ↔ FORCE")
    root.configure(bg="#141e20")
    root.resizable(False, False)
    ink, panel, lime = "#e6e9db", "#253535", "#b6ed80"
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=panel, foreground=ink, fieldbackground="#101818",
                    font=("Segoe UI", 11), padding=5)
    style.map("TButton", background=[("active", "#426051")])
    shell = ttk.Frame(root, padding=15)
    shell.pack(padx=10, pady=10)
    ttk.Label(shell, text="RECALL   /   EXCHANGE", foreground=lime,
              font=("Consolas", 22, "bold")).pack(anchor="w")
    ttk.Label(shell, text="PC   →   SSD250g   /   TROLLfx_Recall     •     Manual load on Force").pack(anchor="w")
    fields = ttk.Frame(shell)
    fields.pack(fill="x")

    def field(label, value, width, choices=None):
        ttk.Label(fields, text=label).pack(side="left")
        var = tk.StringVar(value=value)
        if choices:
            control = ttk.Combobox(fields, textvariable=var, width=width, values=choices, state="readonly")
        else:
            control = ttk.Entry(fields, textvariable=var, width=width)
        control.pack(side="left")
        return var

    host = field("SSH", "akai-force", 15)
    room = field("Room", "bench", 14)
    author = field("By", "PC", 12)
    fields = ttk.Frame(shell)
    fields.pack(fill="x")
    bpm = field("BPM", "103", 5)
    bars = field("Bars", "4", 3, (1, 2, 4, 8))
    back = field("Bars back", "0", 4)
    extract = tk.BooleanVar(value=True)
    ttk.Checkbutton(fields, text="Extract complete bars", variable=extract).pack(side="left")
    ttk.Label(shell, text="Select a slot. Drop reads a PC WAV. Grab saves a copy. Collect reads send-N.wav.").pack()
    slots = tk.Listbox(shell, height=8, width=74, font=("Consolas", 12), bg="#101818",
                       fg=ink, selectbackground=lime, selectforeground="#101818",
                       exportselection=False, activestyle="none")
    slots.pack(fill="x", pady=8)
    status = tk.StringVar(value="Start with Probe to test your existing SSH connection.")
    actions = ttk.Frame(shell)
    actions.pack()
    ttk.Label(shell, textvariable=status, wraplength=660, foreground=lime).pack(anchor="w")
    results = queue.Queue()
    buttons = []

    def show(rows=None, selected=0):
        slots.delete(0, "end")
        for index in range(8):
            m = rows[index] if rows else None
            label = "unchecked" if rows is None else "no published loop"
            if m:
                label = (f"{str(m['contributor'])[:16]:16}   {m['bpm']} BPM   "
                         f"{m['bars']} bars   {m['rate']} Hz")
            slots.insert("end", f"  {index+1:02}    {label}")
        slots.selection_set(selected)

    def finish():
        try:
            message, rows, selected, target = results.get_nowait()
        except queue.Empty:
            root.after(100, finish)
            return
        for b in buttons:
            b.configure(state="normal")
        if target != (host.get(), room.get()):
            message = f"{target[0]} / {target[1]} • {message}"
        elif rows:
            show(rows, selected)
        status.set(message)

    def start(action):
        index = next(iter(slots.curselection()), 0)
        number = index + 1
        alias, name, by = host.get(), room.get(), author.get()
        path = None
        try:
            if action in ("Drop", "Collect"):
                tempo, length = int(bpm.get()), int(bars.get())
                offset = int(back.get()) if action == "Drop" and extract.get() else None
            if action == "Drop":
                path = filedialog.askopenfilename(filetypes=[("PCM16 stereo", "*.wav")])
            elif action in ("Grab", "Collect"):
                path = filedialog.asksaveasfilename(defaultextension=".wav", initialfile=f"slot-{number}.wav")
            if path == "":
                return
        except ValueError:
            status.set("Enter whole numbers for BPM, bars and offset.")
            return
        for b in buttons:
            b.configure(state="disabled")
        status.set(f"{action} • {alias} / {name}…")

        def work():
            rows = None
            try:
                remote = exchange.Force(alias, name)
                if action == "Probe":
                    remote.probe()
                    message = "PASS • one second of silence returned byte-for-byte."
                elif action == "Refresh":
                    rows = [exchange.metadata(remote, n) for n in range(1, 9)]
                    message = f"Read slots on {alias} / {name}."
                elif action == "Drop":
                    m = exchange.drop(remote, number, path, tempo, length, by, offset)
                    message = f"Verified slot {number} • {m['frames']} frames. Refresh to list."
                else:
                    if action == "Grab":
                        exchange.grab(remote, number, path)
                    else:
                        exchange.collect(remote, number, path, tempo, length)
                    message = f"Saved {Path(path).name}"
            except Exception as exc:
                message = f"{action} failed • {exc}"
            results.put((message, rows, index, (alias, name)))

        threading.Thread(target=work, daemon=False).start()
        root.after(100, finish)

    for action in ("Probe", "Refresh", "Drop", "Grab", "Collect"):
        button = ttk.Button(actions, text=action, command=lambda a=action: start(a))
        button.pack(side="left", padx=3)
        buttons.append(button)
    show()
    for var in (host, room):
        var.trace_add("write", lambda *_: show())
    root.mainloop()


if __name__ == "__main__":
    main()
