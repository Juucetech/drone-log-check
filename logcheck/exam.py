"""Plant fake faults in real logs and count how many the checks catch.

Nobody has listed the real faults in these logs, so this is how we find out
whether the checks work: we know exactly where we put each fake one.

Run it with:  python -m logcheck.exam logs/*.ulg
"""

import sys
from collections import Counter

import numpy as np

from .checks import find_gaps, find_spikes, find_stuck
from .log import check_motion, read_motion

TRIES = 200


def plant_stuck(time, values, at, seconds):
    """Freeze the sensor at whatever it was reading."""
    values = values.copy()
    values[at:np.searchsorted(time, time[at] + seconds)] = values[at]
    return time, values


def plant_spike(time, values, at, times_wobble):
    """Bump one reading by a multiple of how much the sensor usually wobbles."""
    values = values.copy()
    values[at] += times_wobble * np.median(np.abs(np.diff(values)))
    return time, values


def plant_gap(time, values, at, seconds):
    """Delete a stretch of readings."""
    keep = (time <= time[at]) | (time > time[at] + seconds)
    return time[keep], values[keep]


EXAMS = [
    ("stuck", plant_stuck, find_stuck, [0.03, 0.06, 0.1, 0.5], "{:.0f} ms", 1000),
    ("spike", plant_spike, find_spikes, [10, 20, 40, 80], "{:.0f}x normal wobble", 1),
    ("gap", plant_gap, lambda time, values, sensor: find_gaps(time, sensor), [0.01, 0.02, 0.05, 0.2], "{:.0f} ms", 1000),
]


def catch_rate(plant, find, size, logs, rng):
    caught = 0
    for _ in range(TRIES):
        time, sensors = logs[rng.integers(len(logs))]
        values = sensors[rng.choice(list(sensors))]
        at = rng.integers(50, len(time) - 200)
        found = find(*plant(time, values, at, size), "sensor")
        # It only counts if the alarm is at the right moment.
        caught += any(p.start <= time[at] + 0.02 and p.end >= time[at] - 0.02 for p in found)
    return 100 * caught / TRIES


def main(paths):
    logs = [read_motion(path) for path in paths]
    minutes = sum(time[-1] - time[0] for time, _ in logs) / 60
    rng = np.random.default_rng(0)
    print(f"{len(logs)} real logs, {minutes:.1f} minutes. {TRIES} faults planted per row.\n")
    for kind, plant, find, sizes, wording, scale in EXAMS:
        for size in sizes:
            rate = catch_rate(plant, find, size, logs, rng)
            print(f"{kind:6} {wording.format(size * scale):22} caught {rate:4.0f}%")
    print("\nAlarms on the untouched logs (false alarms, or real faults nobody listed):")
    counts = Counter(p.kind for time, sensors in logs for p in check_motion(time, sensors))
    for kind in ("stuck", "spike", "gap"):
        print(f"{kind:6} {counts[kind]}")


if __name__ == "__main__":
    main(sys.argv[1:])
