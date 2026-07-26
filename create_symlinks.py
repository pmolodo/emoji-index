#!/usr/bin/env python

"""Create nicely-named symlinks"""

import argparse
import inspect
import json
import os
import sys
import traceback

from pathlib import Path

THIS_FILE = Path(inspect.getsourcefile(lambda: None) or __file__).absolute()
THIS_DIR = THIS_FILE.parent

EMOJI_LIST_FILENAME = "realityripple_emoji_list.json"
EMOJI_LIST_PATH = THIS_DIR / EMOJI_LIST_FILENAME

###############################################################################
# Core functions
###############################################################################


def create_symlinks():
    print(f"Making symlinks under: {THIS_DIR}")

    emoji_data = read_emoji_data()


def read_emoji_data():
    with open(EMOJI_LIST_PATH, "r", encoding="utf8") as reader:
        return json.load(reader)


###############################################################################
# CLI
###############################################################################


def get_parser():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    return parser


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    parser = get_parser()
    parser.parse_args(argv)
    try:
        create_symlinks()
    except Exception:  # pylint: disable=broad-except

        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
