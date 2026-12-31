"""Run it with:  python -m logcheck your_flight.ulg"""

import argparse
from collections import Counter

from .draw import draw_log
from .log import check_log


def main():
    parser = argparse.ArgumentParser(prog="logcheck", description="Find sensor problems in a PX4 flight log.")
    parser.add_argument("logs", nargs="+", help=".ulg files")
    parser.add_argument("--most", type=int, default=15, help="how many problems to print per log")
    parser.add_argument("--picture", action="store_true", help="also save a picture of each log")
    args = parser.parse_args()
    for path in args.logs:
        problems = check_log(path)
        print(f"\n{path}: {len(problems)} problem{'' if len(problems) == 1 else 's'}")
        if problems:
            print("  " + ", ".join(f"{n} {kind}" for kind, n in Counter(p.kind for p in problems).items()))
        for p in problems[:args.most]:
            print(f"  {p.start:8.2f} s  {p.sensor:16} {p.kind:8} {p.detail}")
        if len(problems) > args.most:
            print(f"  ...and {len(problems) - args.most} more")
        if args.picture:
            print(f"  Saved {draw_log(path, problems)}")


if __name__ == "__main__":
    main()
