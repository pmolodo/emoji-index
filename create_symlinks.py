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
BY_GROUP = "byGroup"
BY_GROUP_FLAT = "byGroupFlat"
BY_NAME = "byName"

SOURCE_DIR_NAME = "source"
SOURCE_PATH = THIS_DIR / SOURCE_DIR_NAME

SKIP_SUBDIRS = ("sources",)  # subdirs under SOURCE_PATH to skip
EMOJI_FILE_EXTENSION = ".png"

###############################################################################
# Core functions
###############################################################################


def create_symlinks():
    print(f"Making symlinks under: {THIS_DIR}")

    all_emoji_data = read_emoji_data()

    # these are just used to validate that there are no name collisions
    groupSubgroupName_to_hash: dict[str, str] = {}
    groupFlatName_to_hash: dict[str, str] = {}
    name_to_hash: dict[str, str] = {}

    # store symlink targets (reltive to per-source-symlink-root)
    hash_to_targets: dict[str, dict[str, str]] = {}

    # build symlink target filenames, and validate that there are no collisions

    for emoji_hash, emoji_info in all_emoji_data.items():
        try:
            if "target" in emoji_info:
                # skip alias entries
                continue
            group: str = sanitize_filename(emoji_info["group"])
            subgroup: str = sanitize_filename(emoji_info["subgroup"])
            name: str = sanitize_filename(emoji_info["name"])

            byName_name = f"{name}{EMOJI_FILE_EXTENSION}"
            byGroup_name = str(Path(group) / subgroup / byName_name)
            byGroupFlat_name = f"({group})({subgroup}) {byName_name}"

            for name, name_to_hash_dict in [
                (byName_name, name_to_hash),
                (byGroup_name, groupSubgroupName_to_hash),
                (byGroupFlat_name, groupFlatName_to_hash),
            ]:
                existing_entry = name_to_hash_dict.get(name)
                if existing_entry is not None:
                    raise RuntimeError(f"emoji list name collision: {name} - {existing_entry} and {emoji_hash}")

            hash_to_targets[emoji_hash] = {
                BY_GROUP: byGroup_name,
                BY_GROUP_FLAT: byGroupFlat_name,
                BY_NAME: byName_name,
            }

        except Exception:  # pylint: disable=broad-except
            print("Errored processing emoji list entry:")
            print(emoji_hash, emoji_info)
            print()
            raise

    source_subdirs = [Path(x.path) for x in os.scandir(SOURCE_PATH) if x.is_dir()]
    for subdir in source_subdirs:
        if subdir.name.startswith(".") or subdir.name in SKIP_SUBDIRS:
            continue  # skip, ie, .github, or "sources"
        source_name = subdir.name

        num_emoji = 0
        for emoji_path in iter_emoji_files(subdir):
            emoji_hash = emoji_path.stem
            emoji_targets = hash_to_targets.get(emoji_hash)
            if not emoji_targets:
                print(f"Warning: skipping apparent emoji file without info: {emoji_path}")
                continue
            try:
                num_emoji += 1

                for group_type, symlink_rel_path in emoji_targets.items():
                    symlink_path = THIS_DIR / group_type / source_name / symlink_rel_path
                    symlink_dir = symlink_path.parent
                    symlink_dir.mkdir(parents=True, exist_ok=True)
                    target_rel_path = emoji_path.relative_to(symlink_dir, walk_up=True)

                    try:
                        symlink_stat = symlink_path.lstat()
                    except FileNotFoundError:
                        # if it doesn't exist, this is fine, continue making link
                        pass
                    else:
                        # if it exists, and is a non-symlink, error
                        if not stat.S_ISLNK(symlink_stat.st_mode):
                            raise RuntimeError(f"symlink target already exists as non-symlink: {symlink_path}")
                        # it is a symlink - check if it's already correct
                        if symlink_path.readlink() == str(target_rel_path):
                            # it's correct, skip
                            continue
                        # otherwise, delete and then continue with making the link
                        symlink_path.unlink()
                    symlink_path.symlink_to(target_rel_path)
            except Exception:  # pylint: disable=broad-except
                print("Errored processing emoji file:")
                print(emoji_path)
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
