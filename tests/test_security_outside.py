"""Security of the outside calls: git remote names, downloads from the Internet, CSV exports."""

from __future__ import annotations

import csv

import pytest

from custom_components.system_hub import house_docs
from custom_components.system_hub.batteries import export
from custom_components.system_hub.git_sync.git import GitError, GitRepo


def _repo(remote: str) -> GitRepo:
    return GitRepo("/tmp", remote=remote, branch="", ssh_key="", author_name="", author_email="")


@pytest.mark.parametrize("remote", ["--upload-pack=touch /tmp/x", "-x", "a b", ""])
async def test_a_remote_that_is_no_name_is_refused(remote):
    repo = _repo(remote)
    assert await repo.remote_url() is None
    with pytest.raises(GitError, match="Invalid remote name"):
        await repo.fetch()


@pytest.mark.parametrize(
    ("ip", "public"),
    [
        ("8.8.8.8", True),
        ("2606:4700::1111", True),
        ("192.168.1.2", False),
        ("100.64.1.1", False),
        ("127.0.0.1", False),
        ("::ffff:127.0.0.1", False),
        ("64:ff9b::7f00:1", False),
        ("fe80::1%eth0", False),
        ("224.0.0.1", False),
    ],
)
def test_public_ip(ip, public):
    assert house_docs._public_ip(ip) is public


async def test_the_resolver_refuses_a_name_with_a_private_address(monkeypatch):
    resolver = house_docs._PublicResolver()

    async def private(host, port=0, family=0):
        return [{"hostname": host, "host": "10.0.0.5", "port": port, "family": family, "proto": 0, "flags": 0}]

    monkeypatch.setattr(resolver._inner, "resolve", private)
    with pytest.raises(OSError, match="not a public address"):
        await resolver.resolve("rebind.example", 80)

    async def public(host, port=0, family=0):
        return [{"hostname": host, "host": "93.184.216.34", "port": port, "family": family, "proto": 0, "flags": 0}]

    monkeypatch.setattr(resolver._inner, "resolve", public)
    assert (await resolver.resolve("example.com", 80))[0]["host"] == "93.184.216.34"
    await resolver.close()


def test_csv_cells_are_never_formulas(tmp_path):
    path = tmp_path / "b.csv"
    export._write_csv(path, [{"name": '=HYPERLINK("http://x")', "area": "-1+2", "level": 40}])
    row = next(csv.DictReader(path.open(encoding="utf-8")))
    assert row == {"name": '\'=HYPERLINK("http://x")', "area": "'-1+2", "level": "40"}
