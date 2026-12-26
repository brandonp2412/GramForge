"""Locate the Reels action rail component shared by two GramForge patches."""
from __future__ import annotations

from pathlib import Path

from smali_match import class_name, loads_constant, one, resource_id, search

VIEWER_CONFIG = "Lcom/instagram/clips/intf/ClipsViewerConfig;"
# Left by patch-reels-actions.py, which deletes the save_count code this looks for.
ACTIONS_REMOVED = "GramForge: removed from Reels"


def locate(root: Path) -> tuple[Path, str, str]:
    """(file, source, class) of the component drawing Like/Repost/Save/More on Reels."""
    more = resource_id(root, "id", "clips_ufi_more_button_component")
    save = resource_id(root, "id", "save_count")
    path = one(
        (p for p in search(root, more)
         if loads_constant(text := p.read_text(), more) and (loads_constant(text, save) or ACTIONS_REMOVED in text)
         and VIEWER_CONFIG in text),
        "Reels action rail component",
    )
    source = path.read_text()
    return path, source, class_name(source)
