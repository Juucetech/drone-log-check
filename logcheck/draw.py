"""Draw a log with its problems marked."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .log import read_motion

COLORS = {"gap": "#c8412b", "stuck": "#7a4fb5", "spike": "#d98a00"}


def draw_log(path, problems):
    time, values = read_motion(path)
    names = [name for name in values if name.startswith("gyro")]
    fig, axes = plt.subplots(3, 1, figsize=(13, 6.5), sharex=True, layout="constrained")
    fig.suptitle(f"How fast the drone was turning: {Path(path).name}", fontsize=15,
                 fontweight="bold", x=0.01, ha="left")
    used = set()
    for ax, name in zip(axes, names):
        ax.plot(time, values[name], color="#35506b", lw=0.6)
        for p in problems:
            if p.kind in COLORS and p.sensor in (name, "motion sensors"):
                label = None if p.kind in used else p.kind
                used.add(p.kind)
                ax.axvline(p.start, color=COLORS[p.kind], lw=1.6, alpha=0.8, label=label)
        ax.set_ylabel(f"{name}\n(radians/s)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[-1].set_xlabel("seconds since the log began")
    if used:
        fig.legend(loc="upper right", ncol=3, frameon=False, fontsize=12)
    out = Path("output") / f"{Path(path).stem}.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return out
