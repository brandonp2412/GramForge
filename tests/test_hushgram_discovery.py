import hashlib
import io
import zipfile
import json
import runpy
from pathlib import Path

import pytest

m = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/discover-hushgram.py"))

def asset(repo, name, data=b"fixture", tag="v0.0.22"):
    return dict(name=name, size=len(data), digest="sha256:" + hashlib.sha256(data).hexdigest(),
                browser_download_url=f"https://github.com/{repo}/releases/download/{tag}/{name}")

def release(*assets, tag="v0.0.22", **kwargs):
    return dict(tag_name=tag, assets=list(assets), draft=False, prerelease=False) | kwargs

def fixture():
    repo = m["REPOS"]["hushgram"][0]
    b = m["select_asset"](release(asset(repo, "patches.mpp")), repo, ".mpp")
    receipt = dict(release=dict(tag=b["tag"], commit="abc"), bundle=dict(file=b["name"], sha256=b["sha256"].upper(), sizeBytes=b["size"]),
                   targets=[dict(source=dict(package="com.instagram.android", versionName=m["VERSION"], versionCode=m["BUILD"], forced=False),
                                 patches=[dict(name=x, applied=True) for x in m["REQUIRED"]])],
                   toolchain=dict(patcherVersion="2.4.0"))
    return b, receipt

def test_receipt_matches():
    b,r = fixture()
    assert m["validate_receipt"](r,b)["build"] == m["BUILD"]

@pytest.mark.parametrize("mutation", ["version","build","forced","missing_patch","digest","tag"])
def test_receipt_rejects(mutation):
    b,r = fixture()
    if mutation == "version": r["targets"][0]["source"]["versionName"] = "457"
    if mutation == "build": r["targets"][0]["source"]["versionCode"] = "0"
    if mutation == "forced": r["targets"][0]["source"]["forced"] = True
    if mutation == "missing_patch": r["targets"][0]["patches"].pop()
    if mutation == "digest": r["bundle"]["sha256"] = "0"*64
    if mutation == "tag": r["release"]["tag"] = "v0.0.23"
    with pytest.raises(ValueError): m["validate_receipt"](r,b)

def test_asset_rejects_missing_digest_and_wrong_origin():
    repo = m["REPOS"]["hushgram"][0]
    a = asset(repo,"patches.mpp")
    for bad in [a | {"digest": ""}, a | {"browser_download_url": "https://example.com/patches.mpp"}]:
        with pytest.raises(ValueError): m["select_asset"](release(bad),repo,".mpp")

def test_stage_checks_download_and_reuses_cache(tmp_path):
    b,r=fixture()
    manifest={"assets":{"hushgram":b}}
    with pytest.raises(ValueError): m["stage"](tmp_path,manifest,True,lambda _: b"bad")
    assert not (tmp_path/"release.json").exists()
    m["stage"](tmp_path,manifest,True,lambda _: b"fixture")
    assert (tmp_path/"hushgram"/b["name"]).read_bytes()==b"fixture"
    m["stage"](tmp_path,manifest,True,lambda _: pytest.fail("cache should be used"))
    assert json.loads((tmp_path/"release.json").read_text())==manifest


def test_incompatible_release_reports_actual_candidate_and_target():
    b, receipt = fixture()
    source = receipt["targets"][0]["source"]
    source.update(versionName="456.0.0.53.78", versionCode="386214574")
    with pytest.raises(ValueError, match=r"HushGram v0\.0\.22.*456\.0\.0\.53\.78"):
        m["validate_receipt"](receipt, b)


def test_candidate_reported_before_receipt_or_other_assets_fail():
    repo = m["REPOS"]["hushgram"][0]
    seen = []
    def get(url):
        if repo in url:
            return release(asset(repo, "patches.mpp"), tag="v0.0.22")
        raise OSError("network unavailable")
    with pytest.raises(ValueError):
        m["discover"](get=get, report_candidate=seen.append)
    assert seen == ["v0.0.22"]


def cli_fixture(tag, patcher):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as jar:
        jar.writestr("app/morphe/patcher/version.properties", f"version={patcher}\n")
    data = stream.getvalue()
    repo = m["REPOS"]["cli"][0]
    return release(asset(repo, f"morphe-desktop-{tag[1:]}-all.jar", data, tag), tag=tag), data


def test_cli_selects_embedded_patcher_not_desktop_tag():
    latest, latest_data = cli_fixture("v2.5.0", "2.7.0")
    older, older_data = cli_fixture("v2.4.0", "2.6.0")
    by_tag = {"v2.5.0": latest_data, "v2.4.0": older_data}
    def get(url):
        return latest if url.endswith("/latest") else [latest, older]
    def load(role, asset):
        return by_tag[asset["tag"]]
    assert m["select_cli"]("2.6.0", get, load)["tag"] == "v2.4.0"
    with pytest.raises(ValueError, match="required patcher 2.5.0"):
        m["select_cli"]("2.5.0", get, load)


def test_invalid_cli_metadata_fails_closed():
    with pytest.raises(ValueError, match="embedded patcher metadata"):
        m["embedded_patcher_version"](b"not a jar")

def test_discovery_rejects_unreleased_457_custom_port():
    bundle, receipt = fixture()
    hush_repo, _ = m["REPOS"]["hushgram"]
    custom_repo, _ = m["REPOS"]["custom"]
    receipt_data = json.dumps(receipt).encode()
    upstream = release(asset(hush_repo, "patches.mpp"),
                       asset(hush_repo, "release-receipt-0.0.22.json", receipt_data))
    def get(url):
        if hush_repo in url:
            return upstream
        if custom_repo in url:
            return release(asset(custom_repo, "patches-2.0.1.mpp", tag="v2.0.1"), tag="v2.0.1")
        pytest.fail("must reject stale custom release before CLI selection")
    def fetch(url):
        return receipt_data if url.endswith(".json") else b"fixture"
    with pytest.raises(ValueError, match="predates validated Instagram"):
        m["discover"](get=get, fetch=fetch)


def test_cli_search_paginates_past_prereleases():
    latest, latest_data = cli_fixture("v2.5.0", "2.7.0")
    older, older_data = cli_fixture("v2.4.0", "2.6.0")
    prereleases = [release(tag=f"v2.5.0-dev.{i}", prerelease=True) for i in range(99)]
    def get(url):
        if url.endswith("/latest"):
            return latest
        if url.endswith("page=1"):
            return [latest, *prereleases]
        assert url.endswith("page=2")
        return [older]
    def load(role, asset):
        return {"v2.5.0": latest_data, "v2.4.0": older_data}[asset["tag"]]
    assert m["select_cli"]("2.6.0", get, load)["tag"] == "v2.4.0"
