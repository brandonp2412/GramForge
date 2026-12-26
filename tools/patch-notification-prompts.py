#!/usr/bin/env python3
"""Suppress Instagram's own prompts asking to turn notifications on.

The code deciding whether to prompt reads two preferences that keep their
names. Some builds have it as a yes/no method and others do it inside the
method that shows the prompt, so both forms are handled.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from smali_match import Edits, PatchMismatch, methods_using_string, signature, stub

NOTE = "GramForge notification prompts suppressed"
PREFERENCES = ("preference_has_allowed_push_system_dialog",
               "preference_has_asked_push_permission_recently_in_nux")
SURFACES = ('"direct_inbox"', '"notification_feed"')
SESSION = "Lcom/instagram/common/session/UserSession;"
CONTEXTS = ("Landroid/content/Context;", "Landroid/app/Activity;")
BODIES = {"Z": "    const/4 v0, 0x0\n\n    return v0", "V": "    return-void"}


def patch(root: Path, *, check: bool = False) -> list[str]:
    allowed, asked = (methods_using_string(root, name) for name in PREFERENCES)
    gates = {
        key: method for key, method in allowed.items()
        if key in asked and any(surface in method for surface in SURFACES)
        and SESSION in signature(method)[1] and signature(method)[1].startswith(CONTEXTS)
        and signature(method)[2] in BODIES
    }
    if not gates:
        raise PatchMismatch("the notification prompt decision was not found")
    edits = Edits()
    for (path, _), method in gates.items():
        edits.replace(path, method, stub(method, BODIES[signature(method)[2]], NOTE), "notification prompt")
    if not check:
        edits.commit()
    return ["notification prompts"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without changing smali")
    args = parser.parse_args()
    try:
        patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Notification prompt patch incompatible with this Instagram build: {exc}\n")
    print(f"GramForge notification prompts {'verified' if args.check else 'suppressed'}")


if __name__ == "__main__":
    main()
