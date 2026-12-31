"""The checks. Each one takes times and values, and returns a list of problems.

A sensor can go wrong in ways that still look like normal numbers, so each
check looks for one specific kind of wrong.
"""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

STUCK_SECONDS = 0.05     # shorter repeats than this are ignored
STUCK_VS_NORMAL = 5      # a repeat must be this many times longer than usual
SPIKE_VS_NOISE = 15      # a spike must be this many times bigger than the noise
SPIKE_NEIGHBOURS = 6     # readings to look at on each side of a spike
SPIKE_VS_NEIGHBOURS = 4  # a spike must be this many times bigger than those
GAP_VS_NORMAL = 4        # a gap must be this many times the usual wait
LOWEST_CELL, HIGHEST_CELL = 2.8, 4.4   # volts a lithium battery cell can be


@dataclass
class Problem:
    kind: str
    sensor: str
    start: float      # seconds since the log began
    end: float
    detail: str


def find_gaps(time, sensor):
    """Times when readings stopped arriving."""
    wait = np.diff(time)
    usual = np.median(wait)
    return [Problem("gap", sensor, time[i], time[i + 1],
                    f"nothing recorded for {1000 * wait[i]:.0f} ms (usually {1000 * usual:.0f} ms)")
            for i in np.flatnonzero(wait > GAP_VS_NORMAL * usual)]


def find_stuck(time, values, sensor):
    """Times when a sensor kept repeating the exact same number.

    Real sensors always jitter a little. An exact repeat means it froze, and
    the drone is flying on old information.
    """
    changed = np.flatnonzero(np.diff(values) != 0) + 1
    starts = np.concatenate([[0], changed])
    ends = np.concatenate([changed, [len(values)]])
    lengths = ends - starts
    if len(changed) == 0:
        return [Problem("stuck", sensor, time[0], time[-1], "never changed at all")]

    # Some sensors repeat a few times normally because they update slowly.
    # Weigh by length so that most of the log decides what "usual" means.
    usual = np.median(np.repeat(lengths, lengths))
    step = np.median(np.diff(time))
    needed = max(STUCK_VS_NORMAL * usual, STUCK_SECONDS / step)
    return [Problem("stuck", sensor, time[starts[i]], time[ends[i] - 1],
                    f"repeated {values[starts[i]]:.3f} exactly {lengths[i]} times in a row")
            for i in np.flatnonzero(lengths > needed)]


def find_spikes(time, values, sensor):
    """Single readings that jump far away and come straight back.

    A loose wire can do that. A real knock can't: it rattles the drone for
    several readings in a row, so its neighbours jump too.
    """
    # Compare each reading with the middle value of the 5 around it. Smooth
    # motion barely differs from that, however fast it is.
    jump = np.abs(values - ndimage.median_filter(values, 5, mode="nearest"))
    noise = np.percentile(jump, 80)
    if noise == 0:
        return []
    around = np.ones(2 * SPIKE_NEIGHBOURS + 1, dtype=bool)
    around[SPIKE_NEIGHBOURS] = False      # everyone nearby except itself
    neighbours = ndimage.maximum_filter(jump, footprint=around, mode="nearest")
    lone = jump > SPIKE_VS_NEIGHBOURS * neighbours
    return [Problem("spike", sensor, time[i], time[i],
                    f"jumped to {values[i]:.2f} for one reading")
            for i in np.flatnonzero(lone & (jump > SPIKE_VS_NOISE * noise))]


def check_battery(time, volts, cells, sensor):
    """Voltages no real battery could have. cells is how many are in the pack."""
    if cells <= 0:
        return []
    each = volts / cells
    # Under 0.5 V a cell usually means it's running on USB with no battery.
    wrong = (each > HIGHEST_CELL) | ((each < LOWEST_CELL) & (each > 0.5))
    if not wrong.any():
        return []
    worst = volts[np.argmax(np.abs(each - 3.7))]
    first, last = np.flatnonzero(wrong)[[0, -1]]
    return [Problem("battery", sensor, time[first], time[last],
                    f"read {worst:.1f} V, but a {cells}-cell battery should be "
                    f"{LOWEST_CELL * cells:.1f} to {HIGHEST_CELL * cells:.1f} V "
                    f"({100 * wrong.mean():.0f}% of readings are wrong)")]
