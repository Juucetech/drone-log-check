"""Download three real PX4 logs to try the tool on.

They're the test files of pyulog, the PX4 team's own log reader (BSD license):
https://github.com/PX4/pyulog
"""

from pathlib import Path
from urllib.request import urlretrieve

SOURCE = "https://raw.githubusercontent.com/PX4/pyulog/main/test/"

folder = Path("logs")
folder.mkdir(exist_ok=True)
for name in ("sample.ulg", "sample_appended.ulg", "sample_log_small.ulg"):
    urlretrieve(SOURCE + name, folder / name)
    print("Downloaded", folder / name)
