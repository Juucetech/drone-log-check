"""Each check should catch its own fault and stay quiet when nothing's wrong."""

import numpy as np
import pytest

from logcheck.checks import check_battery, find_gaps, find_spikes, find_stuck

TIME = np.arange(0, 20, 0.004)     # 250 readings a second


@pytest.fixture
def healthy():
    """A drone rocking back and forth, plus a little sensor noise."""
    noise = np.random.default_rng(0).normal(0, 0.01, len(TIME))
    return np.sin(TIME * 3) + noise


def test_healthy_sensor_raises_nothing(healthy):
    assert find_gaps(TIME, "s") == []
    assert find_stuck(TIME, healthy, "s") == []
    assert find_spikes(TIME, healthy, "s") == []


def test_gap():
    keep = (TIME < 5) | (TIME > 5.1)
    [gap] = find_gaps(TIME[keep], "s")
    assert gap.start == pytest.approx(5, abs=0.01)


def test_stuck(healthy):
    healthy[1000:1100] = healthy[1000]
    [stuck] = find_stuck(TIME, healthy, "s")
    assert (stuck.start, stuck.end) == pytest.approx((4.0, 4.396), abs=0.005)


def test_sensor_that_never_works():
    assert find_stuck(TIME, np.zeros(len(TIME)), "s")[0].detail == "never changed at all"


def test_slow_sensor_is_not_stuck():
    # Updates once every 25 readings, so it repeats itself all the time.
    slow = np.repeat(np.random.default_rng(1).normal(size=200), 25)
    assert find_stuck(TIME, slow, "s") == []


def test_spike(healthy):
    healthy[2000] += 5
    [spike] = find_spikes(TIME, healthy, "s")
    assert spike.start == pytest.approx(8.0)


def test_a_real_knock_is_not_a_spike(healthy):
    # A knock rings for a while and dies away.
    ring = 5 * np.cos(np.arange(40) * 1.9) * np.exp(-np.arange(40) / 10)
    healthy[2000:2040] += ring
    assert find_spikes(TIME, healthy, "s") == []


def test_battery():
    time = np.arange(5.0)
    assert check_battery(time, np.full(5, 11.8), 3, "b") == []
    assert check_battery(time, np.zeros(5), 3, "b") == []      # just on USB
    assert "3-cell" in check_battery(time, np.full(5, 175.0), 3, "b")[0].detail
