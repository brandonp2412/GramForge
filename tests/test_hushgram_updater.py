"""Exercise the replacement updater's fail-closed promotion and locking."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
STOCK_SHA = "f94511e22f240683afb47c52f01db123824a61106eeffd7d4e8da3e0291d6fdc"

def digest(data):
    return hashlib.sha256(data).hexdigest()

@pytest.fixture
def setup(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    cache = tmp_path / "cache"
    cache.mkdir()
    stock = tmp_path / "stock.xapk"
    stock.write_bytes(b"test stock")
    releases = tmp_path / "releases"
    manifest = {"target": {"version": "458.0.0.58.163", "build": "386421780"}, "assets": {}}
    for role in ("hushgram", "custom", "cli"):
        folder = releases / role
        folder.mkdir(parents=True)
        data = role.encode()
        (folder / "bundle.jar").write_bytes(data)
        manifest["assets"][role] = {"name": "bundle.jar", "sha256": digest(data), "tag": "v2.0.2"}
    (releases / "release.json").write_text(json.dumps(manifest))
    update = repo / "update-apps.sh"
    # Only replace the test fixture's stock fingerprint, leaving the actual pipeline intact.
    update.write_text((ROOT / "update-apps.sh").read_text().replace(STOCK_SHA, digest(stock.read_bytes())))
    update.chmod(0o755)
    shutil.copytree(ROOT / "lib", repo / "lib")
    shutil.copytree(ROOT / "tools", repo / "tools")
    shutil.copytree(ROOT / "assets", repo / "assets")
    (repo / "APKEditor.jar").write_bytes(b"test editor")
    build = repo / "build-instagram.sh"
    build.write_text("""#!/usr/bin/env bash
set -eu
mkdir .test-build-lock || exit 91
trap 'rmdir .test-build-lock' EXIT
printf 'build\n' >> .test-build-count
sleep 0.2
[[ ! -e .test-build-fail ]] || exit 92
printf 'new verified candidate' > "$2/gramforge.apk"
printf '{}' > "$2/patch-report.json"
""")
    build.chmod(0o755)
    env = os.environ | {
        "GRAMFORGE_CONFIG_FILE": "/dev/null",
        "GRAMFORGE_SKIP_UPDATE_CHECK": "true",
        "GRAMFORGE_RELEASE_DIR": str(releases),
        "GRAMFORGE_STOCK_XAPK": str(stock),
        "GRAMFORGE_BUILD_TMPDIR": str(cache),
        "GRAMFORGE_EXPECTED_SIGNER_SHA256": "a" * 64,
        "HOME": str(tmp_path),
    }
    return repo, env, releases

def run_update(repo, env):
    return subprocess.run(["bash", str(repo / "update-apps.sh")], cwd=repo, env=env, capture_output=True, text=True)

def test_atomic_promotion_and_no_repeat(setup):
    repo, env, _ = setup
    out = repo / "apk/instagram-patched-458.0.0.58.163.apk"
    out.parent.mkdir()
    out.write_bytes(b"old production")
    (repo / ".patched-app-state").write_text("INSTAGRAM_PATCH_PROFILE=old\n")
    assert run_update(repo, env).returncode == 0
    assert out.read_bytes() == b"new verified candidate"
    assert list((out.parent / "rollback").glob("*.apk"))[0].read_bytes() == b"old production"
    assert run_update(repo, env).returncode == 0
    assert (repo / ".test-build-count").read_text().splitlines() == ["build"]

def test_bad_asset_and_build_failure_preserve_existing(setup):
    repo, env, releases = setup
    assert run_update(repo, env).returncode == 0
    state = (repo / ".patched-app-state").read_bytes()
    out = repo / "apk/instagram-patched-458.0.0.58.163.apk"
    original = out.read_bytes()
    asset = releases / "custom/bundle.jar"
    asset.write_bytes(b"tampered")
    assert run_update(repo, env).returncode != 0
    asset.write_bytes(b"custom")
    (repo / "tools/patch-comment-filter.py").open("a").write("\n# force a new profile\n")
    (repo / ".test-build-fail").touch()
    assert run_update(repo, env).returncode != 0
    assert (repo / ".patched-app-state").read_bytes() == state
    assert out.read_bytes() == original

def test_concurrent_updates_only_build_once(setup):
    repo, env, _ = setup
    cmd = ["bash", str(repo / "update-apps.sh")]
    first = subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    second = subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    first.communicate(timeout=20)
    second.communicate(timeout=20)
    assert first.returncode == second.returncode == 0
    assert (repo / ".test-build-count").read_text().splitlines() == ["build"]

def test_reject_stock_digest_mismatch(setup):
    repo, env, _ = setup
    Path(env["GRAMFORGE_STOCK_XAPK"]).write_bytes(b"not the stock APK")
    assert run_update(repo, env).returncode != 0
    assert not (repo / ".test-build-count").exists()

def test_reject_stale_custom_release_and_wrong_build(setup):
    repo, env, releases = setup
    manifest_path = releases / "release.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["assets"]["custom"]["tag"] = "v2.0.1"
    manifest_path.write_text(json.dumps(manifest))
    assert run_update(repo, env).returncode != 0
    assert not (repo / ".test-build-count").exists()
    manifest["assets"]["custom"]["tag"] = "v2.0.2"
    manifest["target"]["build"] = "386214574"
    manifest_path.write_text(json.dumps(manifest))
    assert run_update(repo, env).returncode != 0
    assert not (repo / ".test-build-count").exists()
