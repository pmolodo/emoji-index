#!/usr/bin/env -S uv run


# /// script
# requires-python = ">=3.8"
# dependencies = [
#     "pathvalidate",
# ]
# ///

"""Create nicely-named symlinks"""

import argparse
import inspect
import json
import os
import stat
import sys
import traceback

from pathlib import Path

from pathvalidate import sanitize_filename

THIS_FILE = Path(inspect.getsourcefile(lambda: None) or __file__).absolute()
THIS_DIR = THIS_FILE.parent

EMOJI_LIST_FILENAME = "realityripple_emoji_list.json"
EMOJI_LIST_PATH = THIS_DIR / EMOJI_LIST_FILENAME
BY_GROUP_BASE_PATH = THIS_DIR / "byGroup"
SOURCE_DIR_NAME = "source"
SOURCE_PATH = THIS_DIR / SOURCE_DIR_NAME

SKIP_SUBDIRS = ("sources",)  # subdirs under SOURCE_PATH to skip
EMOJI_FILE_EXTENSION = ".png"

###############################################################################
# Core functions
###############################################################################


def create_symlinks():
    print(f"Making symlinks under: {THIS_DIR}")

    BY_GROUP_BASE_PATH.mkdir(exist_ok=True)

    # up subgroup / group / source_name / byGroup
    symlink_target_base_dir = Path(f"../../../../{SOURCE_DIR_NAME}")

    all_emoji_data = read_emoji_data()

    source_subdirs = [Path(x.path) for x in os.scandir(SOURCE_PATH) if x.is_dir()]
    for subdir in source_subdirs:
        if subdir.name.startswith(".") or subdir.name in SKIP_SUBDIRS:
            continue  # skip, ie, .github, or "sources"
        source_name = subdir.name
        byGroupDir = BY_GROUP_BASE_PATH / source_name
        byGroupDir.mkdir(exist_ok=True)
        symlink_target_dir = symlink_target_base_dir / source_name
        num_emoji = 0
        for emoji_path in iter_emoji_files(subdir):
            emoji_hash = emoji_path.stem
            emoji_info = all_emoji_data.get(emoji_hash)
            if not emoji_info:
                print(f"Warning: skipping apparent emoji file without info: {emoji_path}")
                continue
            try:
                num_emoji += 1
                group: str = sanitize_filename(emoji_info["group"])
                subgroup: str = sanitize_filename(emoji_info["subgroup"])
                name: str = sanitize_filename(emoji_info["name"])
                filename = name + EMOJI_FILE_EXTENSION
                target_filename = emoji_hash + EMOJI_FILE_EXTENSION
                group_dir = byGroupDir / group
                group_dir.mkdir(exist_ok=True)
                subgroup_dir = group_dir / subgroup
                subgroup_dir.mkdir(exist_ok=True)
                symlink_path = subgroup_dir / filename
                symlink_target_path = symlink_target_dir / target_filename
                try:
                    symlink_stat = symlink_path.lstat()
                except FileNotFoundError:
                    # if it doesn't exist, this is fine, continue making link
                    pass
                else:
                    sym_mode = symlink_stat.st_mode
                    # if it exists, and is a non-symlink, error
                    if not stat.S_ISLNK(sym_mode):
                        raise RuntimeError(f"symlink target already exists as non-symlink: {symlink_path}")
                    # it is a symlink - check if it's already correct
                    if symlink_path.readlink() == str(symlink_target_path):
                        # it's correct, skip
                        continue
                    # otherwise, delete and then continue with making the link
                    symlink_path.unlink()
                symlink_path.symlink_to(symlink_target_path)
            except Exception:  # pylint: disable=broad-except
                print("Errored processing emoji:")
                print(emoji_path, emoji_info)
                print()
                raise
        print(f"{source_name}: {num_emoji}")

    # for emoji_hash, emoji_info in all_emoji_data.items():
    #     try:
    #         # for now, ignore aliases
    #         if "target" in emoji_info:
    #             continue

    #         group = emoji_info["group"]
    #         subgroup = emoji_info["subgroup"]
    #     except Exception:  # pylint: disable=broad-except
    #         print("Errored processing emoji:")
    #         print(emoji_info)
    #         print()
    #         raise


def read_emoji_data():
    with open(EMOJI_LIST_PATH, "r", encoding="utf8") as reader:
        return json.load(reader)


def iter_emoji_files(subdir: Path):
    for entry in os.scandir(subdir):
        if not entry.is_file():
            continue
        path = Path(entry)
        if path.suffix.lower() == EMOJI_FILE_EXTENSION:
            yield path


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
