"""Check every patch against real decoded Instagram releases, when some are at hand.

Stock APKs cannot be kept in the repository. Point GRAMFORGE_STOCK_CORPUS at a
folder holding one Apktool-decoded release per subfolder.
"""
import os
import runpy
from pathlib import Path

import pytest
from test_structural_patches import ORDER

ROOT = Path(__file__).resolve().parents[1]
CORPUS = os.environ.get("GRAMFORGE_STOCK_CORPUS")
RELEASES = sorted(p for p in Path(CORPUS).iterdir() if (p / "res/values/public.xml").is_file()
                  and not list(p.glob("smali*/com/gramforge"))) if CORPUS else []


@pytest.mark.skipif(not RELEASES, reason="GRAMFORGE_STOCK_CORPUS is not set")
@pytest.mark.parametrize("name", ORDER)
@pytest.mark.parametrize("release", RELEASES, ids=lambda p: p.name)
def test_patch_matches_release(release, name):
    assert runpy.run_path(str(ROOT / f"tools/patch-{name}.py"))["patch"](release, check=True)
