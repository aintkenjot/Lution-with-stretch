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
}


def load_config():
    try:
        return json.loads(CONFIG_FILE.read_text())
    except (OSError, json.JSONDecodeError):
        return {"enabled": False, "preset": "1280x1024 (4:3)"}


def save_config(enabled, preset):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps({"enabled": enabled, "preset": preset}, indent=2))


def wrap_command(args):
    """Wrap a launch command with gamescope if stretched res is enabled."""
    cfg = load_config()
    res = PRESETS.get(cfg.get("preset"))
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


def build_ui(parent):
    """Attach the stretch toggle + preset dropdown to a tkinter frame."""
    cfg = load_config()
    enabled_var = tk.BooleanVar(value=cfg["enabled"])
    preset_var = tk.StringVar(value=cfg["preset"])

    def on_change(*_):
        save_config(enabled_var.get(), preset_var.get())

    frame = tk.Frame(parent)
    tk.Checkbutton(frame, text="stretch res", variable=enabled_var, command=on_change).pack(side="left")
    tk.OptionMenu(frame, preset_var, *PRESETS.keys(), command=on_change).pack(side="left", padx=4)
    return frame
