#!/usr/bin/env python3
"""Discover and stage HushGram releases; never install or modify production state."""
import argparse
import hashlib
import http.client
import io
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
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
MIN_CUSTOM_VERSION = (2, 0, 2)  # first released bundle with the 457 native ports
UNAVAILABLE = 75  # EX_TEMPFAIL: the network or GitHub is down, try again later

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
    return {"repo": repo, "tag": tag, "name": name, "url": url, "sha256": digest[7:], "size": size}

def verified_bytes(asset, fetch):
    data = fetch(asset["url"])
    if len(data) != asset["size"] or hashlib.sha256(data).hexdigest() != asset["sha256"]:
        raise ValueError(f"Asset digest or size mismatch: {asset['name']}")
    return data

def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "GramForge/1"})
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read()

def version_key(version):
    return tuple(map(int, version.split(".")))

def validate_receipt(receipt, bundle):
    """Return the newest Instagram release upstream validated with every patch GramForge needs."""
    release = receipt["release"]
    b = receipt["bundle"]
    if release["tag"] != bundle["tag"] or b["file"] != bundle["name"] or b["sha256"].lower() != bundle["sha256"] or b["sizeBytes"] != bundle["size"]:
        raise ValueError("Release receipt does not match the bundle asset")
    builds, reasons = {}, []
    for target in receipt["targets"]:
        source = target["source"]
        version, build = source["versionName"], str(source["versionCode"])
        if source["package"] != "com.instagram.android" or source.get("forced", False):
            continue
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version) or not re.fullmatch(r"[0-9]+", build):
            raise ValueError(f"Upstream receipt has an invalid Instagram version: {version} ({build})")
        missing = REQUIRED - {x["name"] for x in target["patches"] if x.get("applied") is True}
        if missing:
            reasons.append(f"{version} ({build}) lacks required patches: {', '.join(sorted(missing))}")
        else:
            builds.setdefault(version, set()).add(build)
    if not builds:
        raise ValueError(f"HushGram {bundle['tag']} validates no usable Instagram release: "
                         + ("; ".join(reasons) or "no Instagram targets"))
    version = max(builds, key=version_key)
    # A version has one build per architecture; fetch-stock.py insists on arm64.
    return {"version": version, "builds": sorted(builds[version]), "source_commit": release["commit"], "patcher_version": receipt["toolchain"]["patcherVersion"]}

def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".stage-")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)

def cached_asset(out, role, asset, fetch):
    dest = out / role / asset["name"]
    if dest.is_file() and dest.stat().st_size == asset["size"]:
        data = dest.read_bytes()
        if len(data) == asset["size"] and hashlib.sha256(data).hexdigest() == asset["sha256"]:
            return data
    data = verified_bytes(asset, fetch)
    atomic_write(dest, data)
    return data


def embedded_patcher_version(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as jar:
            metadata = jar.read("app/morphe/patcher/version.properties").decode("ascii")
    except (zipfile.BadZipFile, KeyError, UnicodeError) as exc:
        raise ValueError("Verified Morphe CLI lacks readable embedded patcher metadata") from exc
    matches = re.findall(r"(?m)^version=([0-9]+(?:\.[0-9]+)+)\r?$", metadata)
    if len(matches) != 1:
        raise ValueError("Verified Morphe CLI has ambiguous embedded patcher version")
    return matches[0]


def select_cli(required, get, load):
    repo, suffix = REPOS["cli"]
    api = f"https://api.github.com/repos/{repo}/releases"
    latest = get(f"{api}/latest")
    seen = set()
    observed = []
    def match(release):
        tag = release.get("tag_name")
        if tag in seen or release.get("draft") or release.get("prerelease"):
            return None
        seen.add(tag)
        asset = select_asset(release, repo, suffix)
        version = embedded_patcher_version(load("cli", asset))
        observed.append(f"{tag}: {version}")
        return asset if version == required else None
    selected = match(latest)
    if selected:
        return selected
    # GitHub includes prereleases in this listing; count stable candidates,
    # not raw entries, and paginate past development release bursts.
    page = 1
    while len(observed) < 10:
        releases = get(f"{api}?per_page=100&page={page}")
        for release in releases:
            selected = match(release)
            if selected:
                return selected
            if len(observed) >= 10:
                break
        if len(releases) < 100:
            break
        page += 1
    raise ValueError(f"No recent stable Morphe CLI embeds required patcher {required}; checked {', '.join(observed)}")


def discover(get=get_json, fetch=fetch_bytes, report_candidate=lambda tag: None, load=None):
    if load is None:
        load = lambda role, asset: verified_bytes(asset, fetch)
    assets = {}
    repo, suffix = REPOS["hushgram"]
    release = get(f"https://api.github.com/repos/{repo}/releases/latest")
    tag = release.get("tag_name", "")
    if isinstance(tag, str) and re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", tag):
        report_candidate(tag)
    assets["hushgram"] = select_asset(release, repo, suffix)
    receipt_asset = select_asset(release, repo, f"release-receipt-{assets['hushgram']['tag'][1:]}.json")
    receipt = json.loads(verified_bytes(receipt_asset, fetch))
    target = validate_receipt(receipt, assets["hushgram"])
    repo, suffix = REPOS["custom"]
    assets["custom"] = select_asset(get(f"https://api.github.com/repos/{repo}/releases/latest"), repo, suffix)
    if tuple(map(int, assets["custom"]["tag"][1:].split("."))) < MIN_CUSTOM_VERSION:
        raise ValueError(f"Custom patch bundle {assets['custom']['tag']} is older than the minimum supported release")
    assets["cli"] = select_cli(target["patcher_version"], get, load)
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
    try:
        manifest = discover(
            report_candidate=lambda tag: print(f"GRAMFORGE_CANDIDATE_HUSHGRAM={tag}", file=sys.stderr, flush=True),
            load=(lambda role, asset: cached_asset(out, role, asset, fetch_bytes)) if args.download else None,
        )
        stage(out, manifest, args.download)
    except urllib.error.HTTPError as exc:
        # 404 is an upstream mistake; rate limits and server errors pass by themselves.
        temporary = exc.code in (403, 408, 429) or exc.code >= 500
        print(f"{'WAITING' if temporary else 'ERROR'}: Release discovery: {exc} ({exc.url})", file=sys.stderr)
        return UNAVAILABLE if temporary else 1
    except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
        print(f"WAITING: Release discovery: {exc}", file=sys.stderr)
        return UNAVAILABLE
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"ERROR: Release discovery: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
