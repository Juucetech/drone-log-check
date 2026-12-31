"""Read a PX4 flight log (.ulg) and run every check on it.

PX4 is free software that flies many kinds of drones.
"""

import numpy as np
from pyulog import ULog

from .checks import check_battery, find_gaps, find_spikes, find_stuck

AXES = ("x", "y", "z")
MOTION_SENSORS = {"gyro_rad": "gyro", "accelerometer_m_s2": "accelerometer"}


def read_motion(path):
    """Return (time in seconds, {sensor name: values})."""
    log = ULog(str(path), ["sensor_combined"])
    if not log.data_list:
        raise ValueError(f"{path} has no motion sensor data")
    data = log.data_list[0].data
    time = seconds(data["timestamp"], log)
    values = {f"{name} {axis}": np.asarray(data[f"{field}[{i}]"], dtype=float)
              for field, name in MOTION_SENSORS.items()
              for i, axis in enumerate(AXES)}
    return time, values


def seconds(timestamp, log):
    return (np.asarray(timestamp, dtype=float) - log.start_timestamp) / 1e6


def check_motion(time, values):
    problems = find_gaps(time, "motion sensors")
    for sensor, numbers in values.items():
        problems += find_stuck(time, numbers, sensor)
        problems += find_spikes(time, numbers, sensor)
    return problems


def check_log(path):
    """Run everything. Returns problems in the order they happened."""
    problems = check_motion(*read_motion(path))
    log = ULog(str(path), ["battery_status"])
    for battery in log.data_list:
        data = battery.data
        if "voltage_v" in data and "cell_count" in data:
            problems += check_battery(seconds(data["timestamp"], log), data["voltage_v"],
                                      int(np.median(data["cell_count"])),
                                      f"battery {battery.multi_id + 1}")
    return sorted(problems, key=lambda p: p.start)
