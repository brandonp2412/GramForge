#!/usr/bin/env python3
"""Hide the Message Requests link beside Messages in the Direct inbox.

The Compose header draws the link as its "header_action_button", so that one
text call is dropped. Older layouts use ordinary views, which the
DirectRequestsHeaderFilter helper hides as the inbox lays itself out.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from smali_match import (
    OBJ,
    Edits,
    PatchMismatch,
    header,
    helper_path,
    methods,
    one,
    search,
    signature,
)

FRAGMENT = '__redex_internal_original_name:Ljava/lang/String; = "DirectInboxFragment"'
MARKER = '"header_action_button"'
HIDDEN = "    # GramForge: Requests header action hidden"
HELPER = Path(__file__).resolve().parents[1] / "assets/smali/direct-requests/DirectRequestsHeaderFilter.smali"


def patch(root: Path, *, check: bool = False) -> list[str]:
    fragment = one(search(root, FRAGMENT), "DirectInboxFragment")
    helper = helper_path(root, fragment, HELPER.name)
    compose = one(search(root, MARKER), "Direct inbox Compose header")
    edits = Edits()

    actions = [m for m in methods(compose.read_text()) if MARKER in m]
    # One composable draws the title with the link, the other the link on its own.
    if len(actions) != 2:
        raise PatchMismatch(f"expected two Requests header composables, found {len(actions)}")
    for method in actions:
        composer = re.match(OBJ, signature(method)[1])
        if composer is None or method.count(MARKER) != 1:
            raise PatchMismatch("Direct Requests composable changed")
        before, after = method.split(MARKER)
        draw = re.search(
            rf"(?m)^    invoke-static(?:/range)? \{{[^}}\n]*\}}, {OBJ}->\w+\({re.escape(composer.group())}"
            rf"{OBJ}[^)\n]*Ljava/lang/String;J\)V$", after)
        if draw is None or after[:draw.start()].count("\n") > 80:
            raise PatchMismatch("Direct Requests text call changed")
        edits.replace(compose, method,
                      before + MARKER + after[:draw.start()] + HIDDEN + after[draw.end():], "Requests header action")

    view = one((m for m in methods(fragment.read_text())
                if header(m).startswith(".method public final onCreateView(")
                and signature(m)[2] == "Landroid/view/View;"), "Direct inbox view")
    hooked, count = re.subn(
        r"(?m)^    return-object ([vp]\d+)$",
        r"    invoke-static/range {\1 .. \1}, "
        r"Lcom/gramforge/DirectRequestsHeaderFilter;->install(Landroid/view/View;)V\n\n    return-object \1", view)
    if count < 1:
        raise PatchMismatch("Direct inbox view is never returned")
    edits.replace(fragment, view, hooked, "Direct inbox view")
    edits.write(helper, HELPER.read_text())
    if not check:
        edits.commit()
    return ["Requests header action", "Requests header view"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without changing smali")
    args = parser.parse_args()
    try:
        patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Message Requests link patch incompatible with this Instagram build: {exc}\n")
    print("GramForge Message Requests link " + ("verified" if args.check else "hidden"))


if __name__ == "__main__":
    main()
