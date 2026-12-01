"""Offline, deterministic cursor motion studies. No tray, hooks, audio or network."""

import math
import time
from functools import lru_cache

from PIL import Image, ImageColor, ImageDraw

CONCEPTS = ("Orbit", "Split Halo", "Pulse Core")
MODES = ("Raw", "Tidy", "Fun")
SCENES = ("Sequence", "Listening", "Transcribing", "Overlap")
RED, AMBER, HOT = "#ff514f", "#ffad35", "#ffe6a6"
DARK, LIGHT = "#191c20", "#f2f3f5"
TAU = math.tau


def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def scene_at(t, scene):
    """Listening intensity, processing intensity, completion progress, accessible label."""
    if scene == "Listening":
        return 1, 0, -1, scene
    if scene == "Transcribing":
        return 0, 1, -1, scene
    u = t % (6 if scene == "Overlap" else 10)
    end = 4 if scene == "Overlap" else 7
    done = (u - end) / 0.6 if end <= u < end + 0.6 else -1
    if scene == "Overlap":
        a = smooth(u / 0.15) if u < end else 0
        return 1, a, done, "Listening + transcribing" if u < end else "Listening"
    handoff = smooth((u - 2) / 0.14)
    mic = 1 - handoff + smooth((u - 4) / 0.16)
    return (
        mic,
        handoff if u < end else 0,
        done,
        (
            "Listening"
            if u < 2 or u >= end
            else "Transcribing"
            if u < 4
            else "Listening + transcribing"
        ),
    )


@lru_cache(maxsize=64)
def rgb(color):
    return ImageColor.getrgb(color)


def render(concept, mode, t, scene="Sequence", size=144, bg=DARK, reduced=False):
    mic, job, done, _ = scene_at(t, scene)
    ss = 3
    side = size * ss
    k = side / 52
    center = side / 2
    im = Image.new("RGB", (side, side), bg)
    d = ImageDraw.Draw(im)

    def ink(color, gain):
        return tuple(
            round(b + (v - b) * max(0, min(1, gain)))
            for b, v in zip(rgb(bg), rgb(color), strict=True)
        )

    def xy(x, y):
        return (center + x * k, center + y * k)

    def point(r, a):
        return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

    def arc(r, start, extent, width, color, gain=1):
        if gain > 0 and extent > 0:
            d.arc(
                (*xy(-r, -r), *xy(r, r)),
                start,
                start + extent,
                fill=ink(color, gain),
                width=max(1, round(width * k)),
            )

    def dot(r, a, rad, color, gain=1):
        x, y = point(r, a)
        d.ellipse((*xy(x - rad, y - rad), *xy(x + rad, y + rad)), fill=ink(color, gain))

    def line(points, width, color, gain):
        d.line(
            [xy(*q) for q in points],
            fill=ink(color, gain),
            width=max(1, round(width * k)),
            joint="curve",
        )

    tidy, fun = mode == "Tidy", mode == "Fun"
    level = (0.5 + 0.5 * math.sin(t * 4.3)) * (0.65 + 0.35 * math.cos(t * 13.7))
    move = 0 if reduced else t
    amp = 0.25 if reduced else 1
    head = -90 + move * 145
    # Integrate a faster angular rate after release; never reseed the traveler.
    cycle = math.floor(t / 10)
    spin = head + (
        0
        if reduced
        else 220 * (cycle * 5 + max(0, min(5, t % 10 - 2)))
        if scene == "Sequence"
        else move * 220
    )
    r = 14 + amp * level
    track = "#8c969f"
    arc(r, 0, 360, 0.65, track, 0.45)
    if mic:
        split = 1 - smooth(done) if done >= 0 else job
        sweep = 360 - 175 * split if concept == 1 else 360
        if fun and concept == 2:
            points = []
            for i in range(97):
                a = TAU * i / 96
                exponent = 1 - 0.4 * level * amp
                points.append(
                    tuple(
                        r * math.copysign(abs(v) ** exponent, v) for v in (math.cos(a), math.sin(a))
                    )
                )
            line(points, 1.4, RED, mic)
        elif concept == 1 and (tidy or fun):
            for i in range(9):
                beat = (1 + math.sin(i * 1.8 + move * 9)) / 2
                arc(
                    r + amp * beat * (1.1 if fun else 0.4),
                    i * sweep / 9,
                    sweep / 9 - 5,
                    1.2 + level * beat * 2,
                    RED,
                    mic,
                )
        else:
            arc(r, 0, sweep, 1 + amp * level, RED, mic * 0.65)
        a = head if concept != 1 else 8 + (sweep - 45) * (1 + math.sin(math.radians(head))) / 2
        arc(r, a - 29, 29, 2.2, RED, mic)
        if tidy:
            for i in range(8):
                angle = (i + 0.5) * sweep / 8
                line(
                    [point(r + 1, angle), point(r + 2.6, angle)], 0.7, RED, mic * (0.5 + level / 2)
                )
        if fun:
            for i in range(3):
                dot(r + 1.3 * math.sin(move * 8 + i), a - 6 * i, 1.45 - i * 0.35, RED, mic)
    if job:
        if concept == 0:
            outer = 14 + 5 * mic
            arc(outer, 0, 360, 0.6, AMBER, 0.26 * job)
            if fun:
                for i in range(7):
                    dot(outer, spin - i * 7, 1.8 - 0.18 * i, AMBER, job * (1 - i / 8))
            else:
                for i in range(3 if tidy else 1):
                    arc(outer, spin + i * 120 - 45, 45, 1.8, AMBER, job)
            dot(outer - 0.6, spin, 1.15, HOT, job)
        elif concept == 1:
            span = 360 - 180 * mic
            count = 8 if tidy else 12 if fun else 1
            for i in range(count):
                pulse = (1 + math.sin(math.radians(spin - i * 28))) / 2
                arc(
                    r + (pulse * amp if fun else 0),
                    -span + i * span / count,
                    span / count - (4 if count > 1 else 0),
                    1.6 + 0.6 * pulse,
                    AMBER,
                    job * (0.4 + 0.6 * pulse),
                )
            arc(r, -span + (span - 28) * (1 + math.sin(math.radians(spin))) / 2, 26, 2, HOT, job)
        else:
            core = 7 + 3 * (1 - mic)
            arc(core, 0, 360, 0.75, AMBER, job * 0.55)
            if fun:
                line(
                    [
                        point(core + (1.8 if i % 4 in (1, 2) else -1.2), spin + i * 15)
                        for i in range(25)
                    ],
                    1.6,
                    AMBER,
                    job,
                )
            else:
                for i in range(3 if tidy else 1):
                    dot(core, spin + 120 * i, 1.8 if tidy else 2.2, AMBER, job)
    if done >= 0:
        fade = 1 - smooth(done)
        radius = 19 - 5 * done if concept == 0 else 15 if concept == 1 else 6 + 13 * done
        arc(radius, 0, 360, 1.2 + fade, HOT, fade)
        if tidy:
            line([(-3, -15), (-1, -13), (3, -17)], 1.5, HOT, fade)
        if fun and not reduced:
            for i in range(10):
                dot(16 + 7 * smooth(done), i * 36 + done * 15, 1.1 * fade + 0.25, AMBER, fade)
    # A stationary pointer provides a size and motion reference.
    pts = [
        xy(x, y) for x, y in [(0, 0), (0, 8), (2.2, 6), (4, 9), (5.2, 8.3), (3.6, 5.3), (6.6, 5.1)]
    ]
    d.polygon(pts, fill="#fbfcfe", outline="#24272d", width=max(1, round(k * 0.55)))
    return im.resize((size, size), Image.Resampling.LANCZOS)


class Studio:
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk

        from PIL import ImageTk

        self.root, self.photo = root, ImageTk.PhotoImage
        root.title("Push-to-talk | Motion Studio")
        root.geometry("834x495")
        root.minsize(650, 420)
        root.configure(bg=DARK)
        self.scene = tk.StringVar(value="Sequence")
        self.mode = tk.StringVar(value="Tidy")
        self.light = tk.BooleanVar()
        self.reduced = tk.BooleanVar()
        self.playing = True
        self.speed = tk.StringVar(value="1x")
        self.t = 0
        self.last = time.perf_counter()
        self.images = []
        self.layouts = {}
        self.paused_dirty = True
        self.timer = None
        controls = ttk.Frame(root, padding=(18, 12))
        controls.pack(fill="x")
        ttk.Label(controls, text="Motion studio", font=("Segoe UI", 17, "bold")).pack(side="left")
        modes = ttk.Frame(controls)
        modes.pack(side="right")
        for name in MODES:
            ttk.Radiobutton(
                modes, text=name, variable=self.mode, value=name, command=self.refresh
            ).pack(side="left", padx=4)
        switch = ttk.Frame(root, padding=(18, 5, 18, 8))
        switch.pack(fill="x")
        for name in SCENES:
            ttk.Radiobutton(
                switch, text=name, value=name, variable=self.scene, command=self.replay
            ).pack(side="left", padx=(0, 12))
        self.stage = tk.Frame(root, bg=DARK)
        self.stage.pack(fill="both", expand=True)
        self.cells = []
        for i in range(len(CONCEPTS)):
            cell = tk.Canvas(self.stage, bg=DARK, highlightthickness=0)
            cell.grid(row=0, column=i, sticky="nsew")
            self.stage.columnconfigure(i, weight=1, uniform="study")
            self.cells.append(cell)
        self.stage.rowconfigure(0, weight=1)
        self.stage.bind("<Configure>", lambda _: self.refresh())
        bar = ttk.Frame(root, padding=(12, 8))
        bar.pack(fill="x")
        self.toggle_button = ttk.Button(bar, text="Pause", width=6, command=self.toggle)
        self.toggle_button.pack(side="left")
        ttk.Button(bar, text="Replay", width=7, command=self.replay).pack(side="left", padx=3)
        ttk.Button(bar, text="Step", width=6, command=self.step).pack(side="left")
        speed = ttk.Combobox(
            bar, state="readonly", width=5, textvariable=self.speed, values=("0.25x", "0.5x", "1x")
        )
        speed.pack(side="left", padx=8)
        ttk.Checkbutton(bar, text="Light", variable=self.light, command=self.refresh).pack(
            side="left"
        )
        ttk.Checkbutton(
            bar, text="Reduced motion", variable=self.reduced, command=self.refresh
        ).pack(side="left")
        self.status = ttk.Label(bar)
        self.status.pack(side="right")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    def refresh(self):
        self.paused_dirty = True

    def replay(self):
        self.t = 0
        self.last = time.perf_counter()
        self.refresh()

    def toggle(self):
        self.playing = not self.playing
        self.toggle_button.configure(text="Pause" if self.playing else "Play")
        self.last = time.perf_counter()
        self.refresh()

    def step(self):
        if self.playing:
            self.toggle()
        self.t += 1 / 60
        self.refresh()

    def tick(self):
        now = time.perf_counter()
        if self.playing:
            self.t += (now - self.last) * float(self.speed.get()[:-1])
        self.last = now
        visible = self.root.winfo_viewable()
        if visible and (self.playing or self.paused_dirty):
            self.draw()
            self.paused_dirty = False
        self.timer = self.root.after(
            max(1, round(1000 / 60 - 1000 * (time.perf_counter() - now)))
            if visible and self.playing
            else 80,
            self.tick,
        )

    def draw(self):
        bg = LIGHT if self.light.get() else DARK
        fg = "#23262a" if self.light.get() else "#f3f4f6"
        muted = "#55606c" if self.light.get() else "#acb5bf"
        scene = self.scene.get()
        _, _, done, status = scene_at(self.t, scene)
        status = "Job complete" if done >= 0 else status
        self.status.configure(text=status)
        refs = []
        for i, c in enumerate(self.cells):
            w, h = c.winfo_width(), c.winfo_height()
            if w < 10 or h < 10:
                continue
            size = max(52, min(180, w - 12, h - 145))

            def label(x, y, txt, font, color, anchor="center", canvas=c):
                canvas.create_text(x, y, text=txt, font=font, fill=color, anchor=anchor)

            if self.layouts.get(i) != (w, h, bg):
                self.layouts[i] = (w, h, bg)
                c.delete("all")
                c.configure(bg=bg)
                if i:
                    c.create_line(0, 16, 0, h - 12, fill=muted, stipple="gray25")
                label(18, 18, f"STUDY   0{i + 1}", ("Segoe UI", 8, "bold"), muted, "w")
                label(18, 43, CONCEPTS[i], ("Segoe UI", 15, "bold"), fg, "w")
                label(w / 2, h - 10, "ACTUAL SIZE", ("Segoe UI", 8), muted)
                c.create_image(w / 2, h / 2, tags="zoom")
                c.create_image(w / 2, h - 43, tags="actual")
            img = render(i, self.mode.get(), self.t, scene, size, bg, self.reduced.get())
            for tag, bitmap in [
                ("zoom", img),
                ("actual", img.resize((52, 52), Image.Resampling.LANCZOS)),
            ]:
                refs.append(self.photo(bitmap))
                c.itemconfigure(tag, image=refs[-1])
        self.images = refs

    def close(self):
        self.root.after_cancel(self.timer)
        self.root.destroy()


def main():
    import sys
    import tkinter as tk

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    Studio(root)
    root.mainloop()


if __name__ == "__main__":
    main()
