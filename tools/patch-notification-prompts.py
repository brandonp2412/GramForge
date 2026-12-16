#!/usr/bin/env python3
"""Suppress Instagram notification permission prompts on Instagram 458 and 459."""

import sys
from pathlib import Path


class PatchMismatch(RuntimeError):
    pass


METHOD_SIGNATURE = (
    ".method public static final "
    "A01(Landroid/content/Context;Lcom/instagram/common/session/UserSession;"
    "Ljava/lang/String;)Z"
)


def patch(root: Path, *, check: bool = False) -> list[str]:
    if not root.is_dir():
        raise PatchMismatch(f"decoded APK directory not found: {root}")

    # Instagram 459 renamed the owner; pick the class that holds the method.
    for version, owner in (("459", "07Uu"), ("458", "03FF")):
        paths = list(root.glob(f"smali*/X/{owner}.smali"))
        if len(paths) == 1 and METHOD_SIGNATURE in paths[0].read_text():
            break
    if len(paths) != 1:
        raise PatchMismatch("458 notification prompt owner changed")

    path = paths[0]
    source = path.read_text()
    lines = source.splitlines()
    marker = next((i for i, line in enumerate(lines)
                   if line.strip() == METHOD_SIGNATURE), None)
    if marker is None:
        raise PatchMismatch(f"{version} notification prompt method changed")

    end = next((i for i in range(marker + 1, len(lines))
                if lines[i].strip() == ".end method"), None)
    if end is None:
        raise PatchMismatch(f"{version} notification prompt method body changed")

    block = lines[marker:end + 1]
    locals_line = next((line for line in block if line.strip().startswith(".locals ")), None)
    if locals_line is None or "preference_has_allowed_push_system_dialog" not in "\n".join(block):
        raise PatchMismatch(f"{version} notification prompt contract changed")
    if "GramForge notification prompts suppressed" in source:
        raise PatchMismatch(f"{version} notification prompts already applied")

    replacement = [
        METHOD_SIGNATURE,
        "    .locals 1",
        "",
        "    # GramForge notification prompts suppressed",
        "    const/4 v0, 0x0",
        "    return v0",
        ".end method",
    ]
    if not check:
        lines[marker:end + 1] = replacement
        path.write_text("\n".join(lines) + "\n")
    return ["notification prompts"]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: patch-notification-prompts.py DECODED_APK_DIR")
    patch(Path(sys.argv[1]))
