#!/usr/bin/env python3
"""Get and verify the stock Instagram release that HushGram validated.

The download source is not trusted. A stock archive is accepted only when every
APK in it carries Meta's signing certificate and it is the exact version, build
and architecture asked for. Prints the path of the verified archive.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PACKAGE = "com.instagram.android"
ABI = "arm64-v8a"
# Meta's current and previous Instagram signing certificates (APK Signature v3 rotation).
CERTIFICATES = {
    "3a10c50c18ba937506c2875e9047be74f8fd8b86fae2ff9feaa50a81fcb4c014",
    "5f3e50f435583c9ae626302a71f7340044087a7e2c60adacfc254205a993e305",
}
UNAVAILABLE = 75  # EX_TEMPFAIL: worth another try later, nothing is wrong
KEEP = 2


class Unavailable(Exception):
    pass


def build_tool(name: str) -> str:
    override = os.environ.get(name.upper())
    if override:
        return override
    sdk = Path(os.environ.get("ANDROID_HOME", "/opt/android-sdk"))
    found = sorted((sdk / "build-tools").glob(f"*/{name}"),
                   key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)])
    if not found:
        raise ValueError(f"Android build-tools {name} is missing")
    return str(found[-1])


def run(*command: str) -> str:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError(f"{Path(command[0]).name} rejected the stock archive: {result.stderr.strip()[-300:]}")
    return result.stdout


def signers(apk: Path) -> set[str]:
    output = run(build_tool("apksigner"), "verify", "--print-certs", str(apk))
    # The source stamp only records which store served the file.
    return {match for line in output.splitlines() if not line.startswith("Source Stamp")
            for match in re.findall(r"certificate SHA-256 digest: ([0-9a-f]{64})$", line)}


def identity(apk: Path) -> tuple[str, str, str, bool]:
    output = run(build_tool("aapt2"), "dump", "badging", str(apk))
    line = output.split("\n", 1)[0]
    match = re.match(r"package: name='([^']*)' versionCode='([^']*)' versionName='([^']*)'", line)
    if match is None:
        raise ValueError("Stock APK has no readable package identity")
    return match[1], match[3], match[2], " split='" in line


def verify(archive: Path, version: str, builds: set[str]) -> str:
    """Raise unless the archive is genuine; return its build number."""
    try:
        with zipfile.ZipFile(archive) as bundle, tempfile.TemporaryDirectory(dir=archive.parent) as temp:
            entries = [e for e in bundle.infolist() if e.filename.lower().endswith(".apk")]
            if not entries or len({Path(e.filename).name for e in entries}) != len(entries):
                raise ValueError("Stock archive has no usable set of APKs")
            base, abis = [], set()
            for number, entry in enumerate(entries):
                apk = Path(temp) / f"{number}.apk"
                with bundle.open(entry) as source, apk.open("wb") as target:
                    shutil.copyfileobj(source, target, 1 << 20)
                certificates = signers(apk)
                if not certificates or not certificates <= CERTIFICATES:
                    raise ValueError(f"{entry.filename} is not signed by Meta")
                package, name, build, split = identity(apk)
                if package != PACKAGE or build not in builds:
                    raise ValueError(f"{entry.filename} is {package} build {build}, expected {PACKAGE} "
                                     f"build {' or '.join(sorted(builds))}")
                if not split:
                    base.append((name, build))
                with zipfile.ZipFile(apk) as contents:
                    abis |= {n.split("/")[1] for n in contents.namelist() if re.match(r"lib/[^/]+/.", n)}
            if len(base) != 1:
                raise ValueError(f"Stock archive has {len(base)} base APKs")
            if base[0][0] != version:
                raise ValueError(f"Stock archive is Instagram {base[0][0]}, expected {version}")
            if ABI not in abis:
                raise ValueError(f"Stock archive has no {ABI} code")
            return base[0][1]
    except zipfile.BadZipFile as exc:
        raise ValueError("Stock archive is not a valid ZIP file") from exc


def download(version: str, folder: Path, attempt=subprocess.run) -> Path:
    apkeep = subprocess.run([str(Path(__file__).with_name("ensure-apkeep.sh"))],
                            capture_output=True, text=True, check=False)
    if apkeep.returncode:
        raise Unavailable(f"apkeep could not be installed: {apkeep.stderr.strip()[-200:]}")
    try:
        result = attempt([apkeep.stdout.strip().splitlines()[-1], "-a", f"{PACKAGE}@{version}", str(folder)],
                         capture_output=True, text=True, check=False, timeout=900)
    except subprocess.TimeoutExpired as exc:
        raise Unavailable(f"downloading Instagram {version} timed out") from exc
    files = [p for p in folder.iterdir() if p.suffix in (".apk", ".xapk")]
    # apkeep exits 0 even when the version does not exist.
    if len(files) != 1:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise Unavailable(f"Instagram {version} is not available to download yet"
                          + (f" ({detail[-1][:160]})" if detail else ""))
    if files[0].suffix == ".apk":  # a release without splits comes as a bare APK
        wrapped = folder / "wrapped.xapk"
        with zipfile.ZipFile(wrapped, "w", zipfile.ZIP_STORED) as bundle:
            bundle.write(files[0], f"{PACKAGE}.apk")
        return wrapped
    return files[0]


def prune(folder: Path, keep: Path) -> None:
    """Drop old downloads made by this tool, which can be fetched again."""
    ours = [p for p in folder.glob("instagram-*.xapk")
            if p != keep and re.fullmatch(r"instagram-\d+(?:\.\d+)+-\d+\.xapk", p.name)]
    for old in sorted(ours, key=lambda p: p.stat().st_mtime, reverse=True)[KEEP - 1:]:
        old.unlink()


def fetch(version: str, builds: set[str], folder: Path, get=download) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for cached in (folder / f"instagram-{version}-{build}.xapk" for build in sorted(builds)):
        if cached.is_file():
            try:
                verify(cached, version, builds)
                return cached
            except ValueError as exc:
                print(f"Discarding cached stock: {exc}", file=sys.stderr)
                cached.unlink()
    with tempfile.TemporaryDirectory(dir=folder, prefix=".download-") as temp:
        archive = get(version, Path(temp))
        final = folder / f"instagram-{version}-{verify(archive, version, builds)}.xapk"
        os.replace(archive, final)
    prune(folder, final)
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--build", required=True, action="append", help="acceptable version code; repeatable")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--cache", type=Path, help="find or download the stock archive here")
    where.add_argument("--verify", type=Path, help="only verify this archive")
    args = parser.parse_args()
    try:
        if not re.fullmatch(r"\d+(?:\.\d+)+", args.version) or not all(b.isdigit() for b in args.build):
            raise ValueError("Invalid Instagram version or build")
        if args.verify:
            verify(args.verify, args.version, set(args.build))
            print(args.verify)
        else:
            print(fetch(args.version, set(args.build), args.cache))
    except Unavailable as exc:
        print(f"WAITING: {exc}", file=sys.stderr)
        return UNAVAILABLE
    except (ValueError, OSError) as exc:
        print(f"ERROR: Stock Instagram: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
