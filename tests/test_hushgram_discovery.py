import hashlib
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
