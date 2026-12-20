import json
import shutil
import tkinter as tk
from pathlib import Path

CONFIG_FILE = Path.home() / ".config" / "lution" / "stretch.json"

NATIVE_W, NATIVE_H = 1920, 1080  # swap for your laptop's native res
PRESETS = {
    "Off (Native)": None,
    "1280x1024 (4:3)": (1280, 1024),
    "1280x960 (4:3)": (1280, 960),
    "1440x1080 (4:3)": (1440, 1080),
    "1024x768 (4:3)": (1024, 768),
    "Custom": "custom",
}


def load_config():
    try:
        data = json.loads(CONFIG_FILE.read_text())
        return {
            "enabled": bool(data.get("enabled", False)),
            "preset": data.get("preset", "1280x1024 (4:3)"),
            "custom_w": int(data.get("custom_w", 1280)),
            "custom_h": int(data.get("custom_h", 1024)),
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return {
            "enabled": False,
            "preset": "1280x1024 (4:3)",
            "custom_w": 1280,
            "custom_h": 1024,
        }


def save_config(enabled, preset, custom_w=1280, custom_h=1024):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(
            {
                "enabled": enabled,
                "preset": preset,
                "custom_w": int(custom_w),
                "custom_h": int(custom_h),
            },
            indent=2,
        )
    )


def get_target_res(cfg):
    val = PRESETS.get(cfg.get("preset"))
    if val == "custom":
        w, h = cfg.get("custom_w", 0), cfg.get("custom_h", 0)
        if w > 0 and h > 0:
            return (w, h)
        return None
    return val


def wrap_command(args):
    """Wrap a launch command with gamescope if stretched res is enabled."""
    cfg = load_config()
    res = get_target_res(cfg)
    if not cfg.get("enabled") or not res or not shutil.which("gamescope"):
        return args

    w, h = res
    return [
        "gamescope",
        "-w", str(w), "-h", str(h),
        "-W", str(NATIVE_W), "-H", str(NATIVE_H),
        "-S", "stretch",
        "-f",
        "--force-grab-cursor",
        "--",
    ] + args


def build_ui(parent, bg="#1e1e1e", fg="#e0e0e0", btn_bg="#6c9bff", btn_fg="#0a0a0a", font=("TkDefaultFont", 13)):
    cfg = load_config()
    enabled_var = tk.BooleanVar(value=cfg["enabled"])
    preset_var = tk.StringVar(value=cfg["preset"])

    root = parent.winfo_toplevel()
    frame = tk.Frame(parent, bg=bg)

    def picker_text():
        if preset_var.get() == "Custom":
            return f"Custom ({cfg['custom_w']}×{cfg['custom_h']})"
        return preset_var.get()

    picker = tk.Frame(frame, bg=btn_bg, cursor="hand2")
    picker_lbl = tk.Label(picker, text=picker_text(), bg=btn_bg, fg=btn_fg, font=font, cursor="hand2")
    arrow_lbl = tk.Label(picker, text="▾", bg=btn_bg, fg=btn_fg, font=font, cursor="hand2")
    picker_lbl.pack(side="left", padx=(12, 6), pady=6)
    arrow_lbl.pack(side="left", padx=(0, 10), pady=6)

    dropdown_frame = [None]
    outside_bind = [None]
    popup_frame = [None]

    def close_menu():
        if dropdown_frame[0] is not None:
            dropdown_frame[0].destroy()
            dropdown_frame[0] = None
        if outside_bind[0] is not None:
            root.unbind("<Button-1>", outside_bind[0])
            outside_bind[0] = None
        arrow_lbl.config(text="▾")

    def close_popup():
        if popup_frame[0] is not None:
            popup_frame[0].destroy()
            popup_frame[0] = None

    def open_custom_popup():
        close_popup()
        pop = tk.Frame(root, bg=bg, highlightthickness=2, highlightbackground=btn_bg, padx=20, pady=16)

        tk.Label(pop, text="Custom Resolution", bg=bg, fg=fg, font=font).pack(pady=(0, 12))

        row = tk.Frame(pop, bg=bg)
        row.pack(pady=(0, 14))

        w_var = tk.StringVar(value=str(cfg["custom_w"]))
        h_var = tk.StringVar(value=str(cfg["custom_h"]))

        entry_opts = dict(
            width=6, justify="center", bg=bg, fg=fg, insertbackground=fg,
            font=font, relief="flat", highlightthickness=1,
            highlightbackground=btn_bg, highlightcolor=btn_bg
        )
        w_entry = tk.Entry(row, textvariable=w_var, **entry_opts)
        x_lbl = tk.Label(row, text="×", bg=bg, fg=fg, font=font)
        h_entry = tk.Entry(row, textvariable=h_var, **entry_opts)

        w_entry.pack(side="left", ipady=5)
        x_lbl.pack(side="left", padx=8)
        h_entry.pack(side="left", ipady=5)

        err_lbl = tk.Label(pop, text="", bg=bg, fg="#ff6b6b", font=font)

        def save_custom(event=None):
            try:
                w = int(w_var.get().strip())
                h = int(h_var.get().strip())
                if w < 100 or h < 100:
                    raise ValueError
            except ValueError:
                err_lbl.config(text="enter valid numbers (e.g. 1440 × 900)")
                err_lbl.pack(pady=(0, 8))
                return

            cfg["custom_w"], cfg["custom_h"] = w, h
            preset_var.set("Custom")
            picker_lbl.config(text=picker_text())
            save_config(enabled_var.get(), "Custom", w, h)
            close_popup()

        btns = tk.Frame(pop, bg=bg)
        btns.pack()

        save_btn = tk.Label(btns, text="Save", bg=btn_bg, fg=btn_fg, font=font, padx=14, pady=5, cursor="hand2")
        cancel_btn = tk.Label(btns, text="Cancel", bg=bg, fg=fg, font=font, padx=14, pady=5,
                              highlightthickness=1, highlightbackground=fg, cursor="hand2")
        save_btn.pack(side="left", padx=(0, 8))
        cancel_btn.pack(side="left")

        save_btn.bind("<Button-1>", save_custom)
        cancel_btn.bind("<Button-1>", lambda e: close_popup())
        w_entry.bind("<Return>", save_custom)
        h_entry.bind("<Return>", save_custom)
        w_entry.bind("<Escape>", lambda e: close_popup())
        h_entry.bind("<Escape>", lambda e: close_popup())

        pop.place(relx=0.5, rely=0.5, anchor="center")
        pop.lift()
        w_entry.focus_set()
        w_entry.select_range(0, "end")
        popup_frame[0] = pop

    def select_preset(name):
        close_menu()
        if name == "Custom":
            open_custom_popup()
            return
        preset_var.set(name)
        picker_lbl.config(text=picker_text())
        save_config(enabled_var.get(), name, cfg["custom_w"], cfg["custom_h"])

    def on_outside_click(event):
        w = event.widget
        if dropdown_frame[0] is None:
            return
        if w in (picker, picker_lbl, arrow_lbl) or str(w).startswith(str(dropdown_frame[0])):
            return
        close_menu()

    def toggle_menu(event=None):
        if dropdown_frame[0] is not None:
            close_menu()
            return

        root.update_idletasks()
        menu = tk.Frame(root, bg=bg, highlightthickness=1, highlightbackground=btn_bg)

        for name in PRESETS.keys():
            item = tk.Label(
                menu, text=name, bg=bg, fg=fg, font=font,
                anchor="w", padx=12, pady=6, cursor="hand2"
            )
            item.pack(fill="x")
            item.bind("<Enter>", lambda e, l=item: l.config(bg=btn_bg, fg=btn_fg))
            item.bind("<Leave>", lambda e, l=item: l.config(bg=bg, fg=fg))
            item.bind("<Button-1>", lambda e, n=name: select_preset(n))

        menu.update_idletasks()
        x = picker.winfo_rootx() - root.winfo_rootx()
        y = picker.winfo_rooty() - root.winfo_rooty() + picker.winfo_height()
        w = max(picker.winfo_width(), menu.winfo_reqwidth())
        h = menu.winfo_reqheight()
        menu.place(x=x, y=y, width=w, height=h)
        menu.lift()

        arrow_lbl.config(text="▴")
        dropdown_frame[0] = menu
        outside_bind[0] = root.bind("<Button-1>", on_outside_click, add="+")

    for w in (picker, picker_lbl, arrow_lbl):
        w.bind("<Button-1>", toggle_menu)

    box = tk.Frame(frame, width=18, height=18, bg=bg, highlightthickness=2, highlightbackground=fg, cursor="hand2")
    box.pack_propagate(False)
    inner = tk.Frame(box, bg=btn_bg, cursor="hand2")

    def render():
        if enabled_var.get():
            inner.pack(fill="both", expand=True, padx=3, pady=3)
            picker.pack(side="left")
        else:
            close_menu()
            close_popup()
            inner.pack_forget()
            picker.pack_forget()

    def on_toggle(event=None):
        close_menu()
        close_popup()
        enabled_var.set(not enabled_var.get())
        save_config(enabled_var.get(), preset_var.get(), cfg["custom_w"], cfg["custom_h"])
        render()

    label = tk.Label(frame, text="Stretch Res", bg=bg, fg=fg, font=font, cursor="hand2")

    for w in (box, inner, label):
        w.bind("<Button-1>", on_toggle)

    box.pack(side="left", padx=(0, 8))
    label.pack(side="left", padx=(0, 10))
    render()

    return frame

