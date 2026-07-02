import json
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk, ImageEnhance

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
TEXT_ASSETS_PATH = BASE / "text_assets.json"

with open(ASSETS / "manifest.json", "r", encoding="utf-8") as f:
    MANIFEST = json.load(f)

with open(TEXT_ASSETS_PATH, "r", encoding="utf-8") as f:
    TEXT_ASSETS = json.load(f)

SCREEN_W, SCREEN_H = MANIFEST["screen_size_px"]
GRID = MANIFEST["board_grid"]
COLS = GRID["columns"]
ROWS = GRID["rows"]
TILE_W = GRID["tile_w"]
TILE_H = GRID["tile_h"]
GAP_X = GRID["gap_x"]
GAP_Y = GRID["gap_y"]
GRID_X = GRID["origin_x"]
GRID_Y = GRID["origin_y"]

LANGS = ["lv", "en"]
PRESETS = TEXT_ASSETS.get("presets", {})
PERMANENT_LINE5 = "MIND THE GAP"
PERMANENT_LINE5_ROW = 4


def _looks_like_time(text):
    t = str(text).strip()
    return len(t) == 5 and t[2] == ":" and t[:2].isdigit() and t[3:].isdigit()


def _format_board_line(text):
    t = str(text).upper().strip()
    if _looks_like_time(t):
        return (" " * (COLS - 5)) + t
    return t[:COLS].ljust(COLS)


def utf8_cells(text):
    text = _format_board_line(text)
    cells = []
    for ch in text:
        cells.append(ch if ch in MANIFEST["characters"] else " ")
    return cells[:COLS]


def darken(img, factor=0.55):
    return ImageEnhance.Brightness(img).enhance(factor)


def crop_top(img):
    return img.crop((0, 0, TILE_W, TILE_H // 2))


def crop_bottom(img):
    return img.crop((0, TILE_H // 2, TILE_W, TILE_H))


class FlipboardSim:
    def __init__(self, root):
        self.root = root
        root.title("Jaungauja Flipboard - text assets simulator")

        self.scale = 1
        self.current_lang = "lv"
        self.current_preset_ix = 0
        self.auto_cycle_enabled = True
        self.auto_cycle_delay_ms = 12000
        self.auto_cycle_lang_next = "en"

        self.bg = Image.open(BASE / MANIFEST["board_background"]).convert("RGBA")
        self.tiles = {}
        for ch, path in MANIFEST["characters"].items():
            self.tiles[ch] = Image.open(BASE / path).convert("RGBA")

        self.current = [[" " for _ in range(COLS)] for _ in range(ROWS)]
        self.target = None
        self.active_cells = []
        self.tick = 0
        self.max_tick = 0

        main = tk.Frame(root, bg="#111")
        main.pack(fill="both", expand=True)

        left = tk.Frame(main, bg="#111")
        left.pack(side="left", padx=10, pady=10)

        self.canvas = tk.Canvas(left, width=SCREEN_W * self.scale, height=SCREEN_H * self.scale,
                                bg="#111", highlightthickness=0)
        self.canvas.pack()
        self.tk_img = None

        right = tk.Frame(main, bg="#111")
        right.pack(side="left", padx=24, pady=18, fill="y")

        tk.Label(right, text="JAUNGAUJA text-asset simulator", bg="#111", fg="#eee",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(right, text="Auto-cycles LV → EN; line 5 always redraws MIND THE GAP.",
                 bg="#111", fg="#999", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 10))

        lang_frame = tk.Frame(right, bg="#111")
        lang_frame.pack(anchor="w", pady=(0, 10))
        tk.Label(lang_frame, text="Language", bg="#111", fg="#aaa").pack(side="left", padx=(0, 8))
        self.lang_buttons = {}
        for lang, caption in [("lv", "LV"), ("en", "EN")]:
            b = tk.Button(lang_frame, text=caption, command=lambda l=lang: self.set_language(l),
                          bg="#333", fg="#eee", relief="flat", width=5)
            b.pack(side="left", padx=(0, 6))
            self.lang_buttons[lang] = b

        self.entries = []
        labels = ["Line 1: destination", "Line 2: departure time", "Line 3: platform", "Line 4: announcement", "Line 5: announcement"]
        for i in range(ROWS):
            tk.Label(right, text=labels[i], bg="#111", fg="#aaa").pack(anchor="w")
            e = tk.Entry(right, font=("Segoe UI", 15), width=22, bg="#050505", fg="#ffd84a",
                         insertbackground="#ffd84a")
            e.pack(anchor="w", pady=(0, 8), ipady=5)
            e.bind("<Control-Return>", lambda ev: self.flip_from_entries())
            self.entries.append(e)

        btn = tk.Button(right, text="FLIP BOARD", command=self.flip_from_entries,
                        bg="#e3c44b", fg="#111", font=("Segoe UI", 13, "bold"),
                        relief="flat", padx=20, pady=8)
        btn.pack(anchor="w", pady=(12, 10))

        tk.Label(right, text="Preset", bg="#111", fg="#aaa").pack(anchor="w")
        self.preset_frame = tk.Frame(right, bg="#111")
        self.preset_frame.pack(anchor="w", pady=(0, 14))
        self.preset_buttons = []

        self.slow_var = tk.IntVar(value=1)
        tk.Checkbutton(right, text="slower / filmable flip", variable=self.slow_var,
                       bg="#111", fg="#aaa", selectcolor="#222", activebackground="#111",
                       activeforeground="#eee").pack(anchor="w", pady=(0, 8))

        self.status = tk.Label(right, text="Status: ready", bg="#111", fg="#888")
        self.status.pack(anchor="w", pady=(8, 0))

        self.refresh_preset_buttons()
        self.apply_preset(0, flip=False)
        self.draw_static_from_entries()
        self.refresh_lang_buttons()
        self.schedule_auto_cycle()

    def refresh_lang_buttons(self):
        for lang, btn in self.lang_buttons.items():
            if lang == self.current_lang:
                btn.configure(bg="#e3c44b", fg="#111")
            else:
                btn.configure(bg="#333", fg="#eee")

    def refresh_preset_buttons(self):
        for btn in self.preset_buttons:
            btn.destroy()
        self.preset_buttons.clear()

        preset_count = len(PRESETS.get(self.current_lang, []))
        for i in range(preset_count):
            b = tk.Button(self.preset_frame, text=str(i + 1), command=lambda ix=i: self.apply_preset(ix),
                          bg="#333", fg="#eee", relief="flat", width=4)
            b.pack(side="left", padx=(0, 6))
            self.preset_buttons.append(b)
        self.highlight_preset_button()

    def highlight_preset_button(self):
        for i, btn in enumerate(self.preset_buttons):
            if i == self.current_preset_ix:
                btn.configure(bg="#e3c44b", fg="#111")
            else:
                btn.configure(bg="#333", fg="#eee")

    def set_language(self, lang):
        if lang not in PRESETS:
            return
        self.current_lang = lang
        presets = PRESETS.get(lang, [])
        if not presets:
            return
        self.current_preset_ix = min(self.current_preset_ix, len(presets) - 1)
        self.refresh_preset_buttons()
        self.refresh_lang_buttons()
        self.apply_preset(self.current_preset_ix)

    def apply_preset(self, ix, flip=True):
        presets = PRESETS.get(self.current_lang, [])
        if not presets:
            return
        if ix < 0 or ix >= len(presets):
            return
        self.current_preset_ix = ix
        preset = presets[ix]
        lines = [preset.get("line1", ""), preset.get("line2", ""), preset.get("line3", ""), preset.get("line4", ""), PERMANENT_LINE5]
        for e, val in zip(self.entries, lines):
            e.delete(0, "end")
            e.insert(0, val)
        self.highlight_preset_button()
        if flip:
            self.flip_from_entries()

    def schedule_auto_cycle(self):
        if not self.auto_cycle_enabled:
            return
        self.root.after(self.auto_cycle_delay_ms, self.auto_cycle_step)

    def auto_cycle_step(self):
        if self.target is not None and self.tick < self.max_tick:
            self.schedule_auto_cycle()
            return

        presets = PRESETS.get(self.current_lang, [])
        if not presets:
            self.schedule_auto_cycle()
            return

        if self.auto_cycle_lang_next == "en":
            self.current_lang = "en"
            self.auto_cycle_lang_next = "lv"
        else:
            self.current_lang = "lv"
            self.auto_cycle_lang_next = "en"
            # advance preset only after both LV and EN have been shown
            next_presets = PRESETS.get(self.current_lang, [])
            if next_presets:
                self.current_preset_ix = (self.current_preset_ix + 1) % len(next_presets)

        presets = PRESETS.get(self.current_lang, [])
        if self.current_preset_ix >= len(presets):
            self.current_preset_ix = 0

        self.refresh_preset_buttons()
        self.refresh_lang_buttons()
        self.apply_preset(self.current_preset_ix, flip=True)
        self.schedule_auto_cycle()

    def show_image(self, img):
        big = img.resize((SCREEN_W * self.scale, SCREEN_H * self.scale), Image.Resampling.NEAREST)
        self.tk_img = ImageTk.PhotoImage(big)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)

    def base_board_with_static_cells(self, temp_current=None):
        img = self.bg.copy()
        cells = temp_current if temp_current is not None else self.current
        for r in range(ROWS):
            for c in range(COLS):
                tile = self.tiles.get(cells[r][c], self.tiles[" "])
                x = GRID_X + c * (TILE_W + GAP_X)
                y = GRID_Y + r * (TILE_H + GAP_Y)
                img.alpha_composite(tile, (x, y))
        return img

    def draw_static_from_entries(self):
        self.entries[PERMANENT_LINE5_ROW].delete(0, "end")
        self.entries[PERMANENT_LINE5_ROW].insert(0, PERMANENT_LINE5)
        for r in range(ROWS):
            self.current[r] = utf8_cells(self.entries[r].get())
        self.current[PERMANENT_LINE5_ROW] = utf8_cells(PERMANENT_LINE5)
        self.show_image(self.base_board_with_static_cells())

    def flip_from_entries(self):
        # Line 5 is permanent and always redrawn, even when unchanged.
        self.entries[PERMANENT_LINE5_ROW].delete(0, "end")
        self.entries[PERMANENT_LINE5_ROW].insert(0, PERMANENT_LINE5)

        self.target = [utf8_cells(e.get()) for e in self.entries]
        self.target[PERMANENT_LINE5_ROW] = utf8_cells(PERMANENT_LINE5)

        self.active_cells = []
        for r in range(ROWS):
            for c in range(COLS):
                force_redraw = (r == PERMANENT_LINE5_ROW)
                if force_redraw or self.current[r][c] != self.target[r][c]:
                    start = c * 2 + r * 4 + ((r + c) % 3)
                    self.active_cells.append({
                        "r": r, "c": c, "start": start, "duration": 11,
                        "from": self.current[r][c],
                        "to": self.target[r][c],
                    })

        if not self.active_cells:
            self.status.configure(text="Status: no changes")
            return

        self.tick = 0
        self.max_tick = max(x["start"] + x["duration"] for x in self.active_cells)
        self.status.configure(text=f"Status: flipping {len(self.active_cells)} cells")
        self.step_animation()

    def make_flip_frame(self, from_ch, to_ch, phase):
        old = self.tiles.get(from_ch, self.tiles[" "])
        new = self.tiles.get(to_ch, self.tiles[" "])
        blank = self.tiles[" "]
        frame = blank.copy()

        old_top = crop_top(old)
        old_bottom = crop_bottom(old)
        new_top = crop_top(new)
        new_bottom = crop_bottom(new)

        if phase <= 0:
            return old.copy()
        if phase == 1:
            frame.alpha_composite(darken(old_top, 0.85), (0, 2))
            frame.alpha_composite(old_bottom, (0, TILE_H // 2))
        elif phase == 2:
            frame.alpha_composite(darken(old_top.resize((TILE_W, max(2, TILE_H // 2 - 6))), 0.55), (0, TILE_H // 2 - 8))
            frame.alpha_composite(darken(old_bottom, 0.70), (0, TILE_H // 2))
        elif phase == 3:
            frame.alpha_composite(darken(blank, 0.38), (0, 0))
        elif phase == 4:
            frame.alpha_composite(darken(blank, 0.26), (0, 0))
        elif phase == 5:
            frame.alpha_composite(darken(blank, 0.34), (0, 0))
            band = Image.new("RGBA", (TILE_W, 8), (70, 70, 64, 75))
            frame.alpha_composite(band, (0, TILE_H // 2 - 4))
        elif phase == 6:
            frame.alpha_composite(darken(blank, 0.45), (0, 0))
        elif phase == 7:
            frame.alpha_composite(darken(new_top, 0.45), (0, 0))
            frame.alpha_composite(darken(new_bottom, 0.65), (0, TILE_H // 2 + 2))
        elif phase == 8:
            frame.alpha_composite(darken(new_top, 0.70), (0, 0))
            frame.alpha_composite(new_bottom, (0, TILE_H // 2))
        elif phase == 9:
            frame = new.copy()
            highlight = Image.new("RGBA", (TILE_W, 2), (255, 255, 220, 35))
            frame.alpha_composite(highlight, (0, TILE_H // 2 - 2))
        else:
            return new.copy()
        return frame

    def step_animation(self):
        img = self.bg.copy()
        active_lookup = {(x["r"], x["c"]): x for x in self.active_cells}

        for r in range(ROWS):
            for c in range(COLS):
                x = GRID_X + c * (TILE_W + GAP_X)
                y = GRID_Y + r * (TILE_H + GAP_Y)
                anim = active_lookup.get((r, c))
                if anim is None:
                    tile = self.tiles.get(self.current[r][c], self.tiles[" "])
                else:
                    local = self.tick - anim["start"]
                    if local < 0:
                        tile = self.tiles.get(anim["from"], self.tiles[" "])
                    elif local >= anim["duration"]:
                        tile = self.tiles.get(anim["to"], self.tiles[" "])
                    else:
                        phase = max(0, min(10, local))
                        tile = self.make_flip_frame(anim["from"], anim["to"], phase)
                img.alpha_composite(tile, (x, y))

        self.show_image(img)

        if self.tick < self.max_tick:
            self.tick += 1
            delay = 45 if not self.slow_var.get() else 70
            self.root.after(delay, self.step_animation)
        else:
            self.current = [row[:] for row in self.target]
            self.show_image(self.base_board_with_static_cells())
            self.status.configure(text="Status: ready")


if __name__ == "__main__":
    root = tk.Tk()
    app = FlipboardSim(root)
    root.mainloop()
