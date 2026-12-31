"""Stock archives come from an untrusted mirror, so check what is refused."""
import runpy
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERSION, BUILD = "460.0.0.45.74", "386614099"
META = "3a10c50c18ba937506c2875e9047be74f8fd8b86fae2ff9feaa50a81fcb4c014"


@pytest.fixture
def stock(tmp_path, monkeypatch):
    m = runpy.run_path(str(ROOT / "tools/fetch-stock.py"))
    facts = {}  # APK content -> (signers, package, version, build, is split)

    def tool(function):
        def read(apk):
            with zipfile.ZipFile(apk) as z:
                return function(facts[z.read("id").decode()])
        return read
    monkeypatch.setitem(m["verify"].__globals__, "signers", tool(lambda f: f[0]))
    monkeypatch.setitem(m["verify"].__globals__, "identity", tool(lambda f: f[1:]))

    def make(path=None, abi="arm64-v8a", **changes):
        base = {"signer": {META}, "package": "com.instagram.android", "version": VERSION, "build": BUILD} | changes
        path = path or tmp_path / "stock.xapk"
        with zipfile.ZipFile(path, "w") as bundle:
            for name, split in (("base.apk", False), ("config.xxhdpi.apk", True)):
                inner = tmp_path / name
                with zipfile.ZipFile(inner, "w") as z:
                    z.writestr("id", name)
                    if not split:
                        z.writestr(f"lib/{abi}/libx.so", b"")
                signer = base["signer"] if split or "split_signer" not in changes else {META}
                facts[name] = (changes.get("split_signer", signer) if split else signer,
                               base["package"], "" if split else base["version"], base["build"], split)
                bundle.write(inner, name)
        return path
    return m, make


def test_genuine_archive_is_accepted(stock):
    m, make = stock
    assert m["verify"](make(), VERSION, {BUILD, "1"}) == BUILD


@pytest.mark.parametrize("changes, reason", [
    ({"signer": {"0" * 64}}, "not signed by Meta"),
    ({"signer": {META, "0" * 64}}, "not signed by Meta"),
    ({"signer": set()}, "not signed by Meta"),
    ({"split_signer": {"0" * 64}}, "not signed by Meta"),
    ({"version": "461.0.0.0.1"}, "expected 460"),
    ({"build": "386614098"}, "expected com.instagram.android build 386614099"),
    ({"package": "com.instagram.lite"}, "expected com.instagram.android"),
    ({"abi": "x86_64"}, "no arm64-v8a"),
])
def test_wrong_archives_are_refused(stock, changes, reason):
    m, make = stock
    with pytest.raises(ValueError, match=reason):
        m["verify"](make(**changes), VERSION, {BUILD})


def test_download_is_cached_reverified_and_pruned(stock, tmp_path):
    m, make = stock
    cache, calls = tmp_path / "cache", []

    def get(version, folder):
        calls.append(version)
        return make(folder / "download.xapk", version=version)
    cache.mkdir()
    personal = cache / "instagram-stock-456.xapk"
    personal.write_bytes(b"not ours")
    first = m["fetch"](VERSION, {BUILD}, cache, get)
    assert first.name == f"instagram-{VERSION}-{BUILD}.xapk"
    assert m["fetch"](VERSION, {BUILD}, cache, get) == first and len(calls) == 1
    first.write_bytes(b"corrupted")
    assert m["fetch"](VERSION, {BUILD}, cache, get) == first and len(calls) == 2
    for newer in ("461.0.0.0.1", "462.0.0.0.1"):
        m["fetch"](newer, {BUILD}, cache, get)
    assert len(list(cache.glob(f"instagram-4*-{BUILD}.xapk"))) == 2 and not first.exists()
    assert personal.exists() and not list(cache.glob(".download-*"))


def test_refused_download_leaves_no_trace(stock, tmp_path):
    m, make = stock
    with pytest.raises(ValueError):
        m["fetch"](VERSION, {BUILD}, tmp_path / "cache", lambda _, d: make(d / "x.xapk", signer={"0" * 64}))
    assert not list((tmp_path / "cache").iterdir())


def test_version_missing_from_the_mirror_means_wait(stock, tmp_path):
    m, _ = stock

    class Done:
        returncode, stdout, stderr = 0, "Downloading...", ""
    m["download"].__globals__["subprocess"] = type("S", (), {
        "run": staticmethod(lambda *a, **k: type("R", (), {"returncode": 0, "stdout": "/apkeep\n", "stderr": ""})()),
        "TimeoutExpired": TimeoutError})
    with pytest.raises(m["Unavailable"], match="not available to download yet"):
        m["download"](VERSION, tmp_path, attempt=lambda *a, **k: Done())
