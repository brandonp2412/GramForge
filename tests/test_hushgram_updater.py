"""Exercise the replacement updater's fail-closed promotion and locking."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERSION, BUILD = "460.0.0.45.74", "386614099"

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
    manifest = {"target": {"version": VERSION, "builds": [BUILD]}, "assets": {}}
    for role in ("hushgram", "custom", "cli"):
        folder = releases / role
        folder.mkdir(parents=True)
        data = role.encode()
        (folder / "bundle.jar").write_bytes(data)
        manifest["assets"][role] = {"name": "bundle.jar", "sha256": digest(data), "tag": "v2.0.2"}
    (releases / "release.json").write_text(json.dumps(manifest))
    update = repo / "update-apps.sh"
    shutil.copy(ROOT / "update-apps.sh", update)
    update.chmod(0o755)
    shutil.copytree(ROOT / "lib", repo / "lib")
    shutil.copytree(ROOT / "tools", repo / "tools")
    shutil.copytree(ROOT / "assets", repo / "assets")
    (repo / "tools/fetch-stock.py").write_text("""import os, sys
with open(".test-fetch-args", "a") as log: log.write(" ".join(sys.argv[1:]) + "\\n")
status = int(os.environ.get("TEST_FETCH_STATUS", "0"))
if status: print("WAITING: not yet", file=sys.stderr)
else: print(os.environ["TEST_STOCK"])
sys.exit(status)
""")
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
        "TEST_STOCK": str(stock),
        "GRAMFORGE_BUILD_TMPDIR": str(cache),
        "GRAMFORGE_EXPECTED_SIGNER_SHA256": "a" * 64,
        "HOME": str(tmp_path),
    }
    return repo, env, releases

def run_update(repo, env):
    return subprocess.run(["bash", str(repo / "update-apps.sh")], cwd=repo, env=env, capture_output=True, text=True, check=False)

def test_atomic_promotion_and_no_repeat(setup):
    repo, env, _ = setup
    out = repo / "apk/instagram-patched-460.0.0.45.74.apk"
    out.parent.mkdir()
    out.write_bytes(b"old production")
    (repo / ".patched-app-state").write_text("INSTAGRAM_PATCH_PROFILE=old\n")
    assert run_update(repo, env).returncode == 0
    assert out.read_bytes() == b"new verified candidate"
    assert next(iter((out.parent / "rollback").glob("*.apk"))).read_bytes() == b"old production"
    assert run_update(repo, env).returncode == 0
    assert (repo / ".test-build-count").read_text().splitlines() == ["build"]

def test_bad_asset_and_build_failure_preserve_existing(setup):
    repo, env, releases = setup
    assert run_update(repo, env).returncode == 0
    state = (repo / ".patched-app-state").read_bytes()
    out = repo / "apk/instagram-patched-460.0.0.45.74.apk"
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

def test_stock_is_requested_for_exactly_the_validated_release(setup):
    repo, env, _ = setup
    assert run_update(repo, env).returncode == 0
    args = (repo / ".test-fetch-args").read_text()
    assert f"--version {VERSION} --build {BUILD} --cache {env['HOME']}/.cache/gramforge/stock" in args
    # Up to date: no reason to look at the stock archive again.
    assert run_update(repo, env).returncode == 0
    assert (repo / ".test-fetch-args").read_text() == args

@pytest.mark.parametrize("status, expected", [(75, 75), (1, 1)])
def test_missing_stock_never_builds(setup, status, expected):
    repo, env, _ = setup
    assert run_update(repo, env | {"TEST_FETCH_STATUS": str(status)}).returncode == expected
    assert not (repo / ".test-build-count").exists()

def test_new_instagram_release_needs_no_code_change(setup):
    repo, env, releases = setup
    assert run_update(repo, env).returncode == 0
    path = releases / "release.json"
    manifest = json.loads(path.read_text())
    manifest["target"] = {"version": "470.0.0.1.2", "builds": ["390000001"]}
    path.write_text(json.dumps(manifest))
    assert run_update(repo, env).returncode == 0
    assert (repo / "apk/instagram-patched-470.0.0.1.2.apk").is_file()
    assert "INSTAGRAM_VERSION=470.0.0.1.2" in (repo / ".patched-app-state").read_text()
    # Going back would need the app's data erased.
    manifest["target"] = {"version": VERSION, "builds": [BUILD]}
    manifest["assets"]["hushgram"]["tag"] = "v2.0.3"
    path.write_text(json.dumps(manifest))
    result = run_update(repo, env)
    assert result.returncode == 1 and "older than the current 470.0.0.1.2" in result.stderr

@pytest.mark.parametrize("target", [{"version": "1.0; id", "builds": [BUILD]}, {"version": VERSION, "builds": []}])
def test_reject_malformed_target(setup, target):
    repo, env, releases = setup
    path = releases / "release.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"target": target}))
    assert run_update(repo, env).returncode != 0
    assert not (repo / ".test-build-count").exists()
