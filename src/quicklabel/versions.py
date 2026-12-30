"""Translate the package version into UI and Windows resource formats."""
import re


def version_parts(raw):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?", raw)
    if not match:
        raise ValueError(f"Unsupported QuickLabel version: {raw}")
    major, minor, patch, stage, serial = match.groups()
    numbers = (int(major), int(minor), int(patch), 0)
    if max(numbers) > 65535:
        raise ValueError(f"Windows version component out of range: {raw}")
    display = f"{major}.{minor}.{patch}"
    if stage:
        label = {"a": "alpha", "b": "beta", "rc": "rc"}[stage]
        display += f"-{label}.{serial}"
    return display, numbers, bool(stage)
