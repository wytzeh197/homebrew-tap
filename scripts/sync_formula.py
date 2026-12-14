"""Sync only a passed, immutable Gyro release's exact Homebrew Formula."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = "https://api.github.com/repos/wytzeh197/Gyro"
DOWNLOAD = "https://github.com/wytzeh197/Gyro/releases/download/"
TAG = re.compile(r"v([0-9]+[.][0-9]+[.][0-9]+)(?:-launch[.][0-9]{8}(?:[.][1-9][0-9]*)?)?")
SHA = re.compile(r"[a-f0-9]{64}")


def request(url, accept):
    with urlopen(Request(url, headers={"Accept": accept, "User-Agent": "gyro-tap-sync"}), timeout=30) as response:
        return response.read()


def api(path):
    return json.loads(request(API + path, "application/vnd.github+json"))


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def validate(release, tag, body):
    match = TAG.fullmatch(tag)
    require(match is not None, "Refusing an unsupported version tag.")
    version = match[1]
    require(release["tag_name"] == tag, "Release tag mismatch.")
    require(
        release.get("immutable") is True
        and not release.get("draft")
        and not release.get("prerelease")
        and release.get("published_at"),
        "Refusing anything other than an immutable, published stable release.",
    )
    assets = {asset["name"]: asset for asset in release["assets"]}
    formula = assets.get("gyro.rb", {})
    require(formula.get("browser_download_url") == DOWNLOAD + tag + "/gyro.rb", "Wrong Formula URL.")
    require(formula.get("digest") == "sha256:" + hashlib.sha256(body).hexdigest(), "Formula digest mismatch.")
    text = body.decode("utf-8")
    require("REPLACE_WITH" not in text, "Refusing the source template.")
    require(re.findall(r'^\s*version "([^"]+)"\s*$', text, re.M) == [version], "Wrong Formula version.")
    require('homepage "https://github.com/wytzeh197/Gyro"' in text, "Wrong Formula homepage.")
    for stanza, arch in (("arm", "aarch64"), ("intel", "x86_64")):
        name = f"gyro-cli-{version}-{arch}-apple-darwin.tar.gz"
        archive = assets.get(name, {})
        digest = archive.get("digest", "").removeprefix("sha256:")
        require(SHA.fullmatch(digest) is not None, f"Missing checksum for {name}.")
        require(archive.get("browser_download_url") == DOWNLOAD + tag + "/" + name, f"Wrong URL for {name}.")
        url = DOWNLOAD + tag + "/gyro-cli-#{version}-" + arch + "-apple-darwin.tar.gz"
        expected = f'on_{stanza} do\n      url "{url}"\n      sha256 "{digest}"\n    end'
        require(expected in text, f"Wrong architecture metadata for {name}.")
    require(len(re.findall(r'^\s*sha256 "[a-f0-9]{64}"\s*$', text, re.M)) == 2, "Unexpected checksum entries.")
    return version


def sync(requested):
    if requested:
        require(TAG.fullmatch(requested) is not None, "Invalid release tag.")
    release = api("/releases/tags/" + quote(requested, safe="") if requested else "/releases/latest")
    tag = release["tag_name"]
    require(TAG.fullmatch(tag) is not None, "Invalid upstream release tag.")
    object_ = api("/git/ref/tags/" + quote(tag, safe=""))["object"]
    for _ in range(3):
        require(re.fullmatch(r"[a-f0-9]{40}", object_["sha"]), "Invalid tag object.")
        if object_["type"] != "tag":
            break
        object_ = api("/git/tags/" + object_["sha"])["object"]
    require(object_["type"] == "commit" and re.fullmatch(r"[a-f0-9]{40}", object_["sha"]), "Tag must resolve to a commit.")
    commit = object_["sha"]
    query = urlencode({"event": "release", "branch": tag, "head_sha": commit, "status": "success", "per_page": 50})
    runs = api("/actions/workflows/publish-homebrew.yml/runs?" + query)["workflow_runs"]
    require(any(
        run["event"] == "release"
        and run["head_branch"] == tag
        and run["head_sha"] == commit
        and run["conclusion"] == "success"
        for run in runs
    ), f"Upstream Homebrew validation has not passed for {tag}; leaving the tap unchanged.")
    body = request(DOWNLOAD + tag + "/gyro.rb", "application/octet-stream")
    version = validate(release, tag, body)
    target = Path("Formula/gyro.rb")
    if target.exists():
        existing = re.search(r'^\s*version "([0-9]+[.][0-9]+[.][0-9]+)"\s*$', target.read_text(), re.M)
        require(existing, "Cannot verify the current Formula version.")
        require(tuple(map(int, version.split("."))) >= tuple(map(int, existing[1].split("."))), "Refusing to downgrade the Formula.")
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(body)
    print(tag)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="")
    sync(parser.parse_args().tag)
