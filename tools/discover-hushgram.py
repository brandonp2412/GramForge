#!/usr/bin/env python3
"""Discover and stage HushGram releases; never install or modify production state."""
import argparse
import hashlib
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path

REPOS = {
    "hushgram": ("SysAdminDoc/HushGram", ".mpp"),
    "custom": ("brandonp2412/instagram-patches", ".mpp"),
    "cli": ("MorpheApp/morphe-desktop", "-all.jar"),
}
# The upstream receipt covers standard installs, not the optional clone patch.
REQUIRED = {
    "HushGram settings", "Hide ads", "Hide paid partnership Reels",
    "Group Instagram's notifications", "Open reel links on that reel", "Hide New message button and suggestions", "Hide Instants",
    "Hide suggested accounts in DMs", "Hide suggested accounts in Reels",
    "Hide suggested people on profiles", "Hide suggested posts",
    "Hide the Reels tab", "Start on x86 devices", "Remove build expired popup",
    "Restore trust on re-signed builds",
}
VERSION = "456.0.0.53.78"
BUILD = "386214574"

def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "GramForge/1", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

def select_asset(release, repo, suffix):
    tag = release.get("tag_name", "")
    if release.get("draft") or release.get("prerelease") or not re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", tag):
        raise ValueError(f"Not a stable release: {repo}")
    matches = [a for a in release["assets"] if a["name"].endswith(suffix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one {suffix} asset for {repo}")
    a = matches[0]
    name = a["name"]
    digest = a.get("digest", "")
    size = a.get("size", 0)
    url = a.get("browser_download_url", "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest) or not isinstance(size, int) or size <= 0:
        raise ValueError(f"Invalid asset metadata for {repo}")
    if url != f"https://github.com/{repo}/releases/download/{tag}/{name}":
        raise ValueError(f"Unexpected asset URL for {repo}")
    return dict(repo=repo, tag=tag, name=name, url=url, sha256=digest[7:], size=size)

def verified_bytes(asset, fetch):
    data = fetch(asset["url"])
    if len(data) != asset["size"] or hashlib.sha256(data).hexdigest() != asset["sha256"]:
        raise ValueError(f"Asset digest or size mismatch: {asset['name']}")
    return data

def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "GramForge/1"})
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read()

def validate_receipt(receipt, bundle, version=VERSION, build=BUILD):
    release = receipt["release"]
    b = receipt["bundle"]
    if release["tag"] != bundle["tag"] or b["file"] != bundle["name"] or b["sha256"].lower() != bundle["sha256"] or b["sizeBytes"] != bundle["size"]:
        raise ValueError("Release receipt does not match the bundle asset")
    targets = [x for x in receipt["targets"] if x["source"]["package"] == "com.instagram.android" and x["source"]["versionName"] == version and str(x["source"]["versionCode"]) == build and not x["source"].get("forced", False)]
    if len(targets) != 1:
        raise ValueError(f"Upstream has no unique validated target for {version} ({build})")
    applied = {x["name"] for x in targets[0]["patches"] if x.get("applied") is True}
    missing = REQUIRED - applied
    if missing:
        raise ValueError("Upstream receipt missing required patches: " + ", ".join(sorted(missing)))
    return {"version": version, "build": build, "source_commit": release["commit"], "patcher_version": receipt["toolchain"]["patcherVersion"]}

def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".stage-")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)

def discover(get=get_json, fetch=fetch_bytes):
    assets = {}
    releases = {}
    for role, (repo, suffix) in REPOS.items():
        release = get(f"https://api.github.com/repos/{repo}/releases/latest")
        releases[role] = release
        assets[role] = select_asset(release, repo, suffix)
    receipt_asset = select_asset(releases["hushgram"], REPOS["hushgram"][0], f"release-receipt-{assets['hushgram']['tag'][1:]}.json")
    receipt = json.loads(verified_bytes(receipt_asset, fetch))
    target = validate_receipt(receipt, assets["hushgram"])
    if assets["cli"]["tag"][1:] != target["patcher_version"]:
        raise ValueError("Latest CLI does not match the HushGram receipt's tested patcher version")
    return {"schema": 1, "status": "discovered-not-approved", "assets": assets, "target": target, "receipt": receipt_asset}

def stage(out, manifest, download=False, fetch=fetch_bytes):
    if download:
        for role, asset in manifest["assets"].items():
            dest = out / role / asset["name"]
            if dest.is_file() and dest.stat().st_size == asset["size"]:
                with dest.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() == asset["sha256"]:
                        continue
            atomic_write(dest, verified_bytes(asset, fetch))
    atomic_write(out / "release.json", (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="verified release staging directory")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    repo = Path(__file__).resolve().parents[1]
    if out == repo or repo in out.parents:
        parser.error("staging directory must be outside the repository")
    manifest = discover()
    stage(out, manifest, args.download)
    print(json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
