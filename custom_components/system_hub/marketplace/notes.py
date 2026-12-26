"""The release notes of a repository whose last install waits for a restart.

Home Assistant gives none for it until the restart, although the Marketplace has read its releases: they are taken from
there, else from GitHub, between the version installed and the latest one, as Home Assistant does otherwise.
"""

from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)


def compile_notes(releases: list[Any], installed: str | None, latest: str | None) -> str:
    """The notes of the releases (newest first) from the latest version down to the installed one, excluded."""
    tags = [getattr(release, "tag_name", None) for release in releases]
    if latest not in tags:
        return ""
    start = tags.index(latest)
    # The installed version isn't among them (too old, removed): the latest one's notes only
    end = tags.index(installed, start) if installed in tags[start:] else start + 1
    parts = [(release.tag_name, (getattr(release, "body", None) or "").strip()) for release in releases[start:end]]
    return "\n\n".join(f"# {tag}\n\n{body}" for tag, body in parts if body)


async def async_pending_notes(repo: Any, installed: str | None, latest: str | None) -> str:
    """The release notes of an update of `repo`, empty when they can't be read (asked for again later)."""
    releases = list(getattr(getattr(repo, "releases", None), "objects", None) or [])
    if latest not in [getattr(release, "tag_name", None) for release in releases]:
        try:
            releases = await repo.get_releases(prerelease=bool(getattr(repo.data, "show_beta", False)))
        except Exception as err:  # noqa: BLE001 - the notes are best effort, whatever the Marketplace raises
            _LOGGER.debug("Could not read the releases of %s: %s", repo.data.full_name, err)
            return ""
    return compile_notes(releases or [], installed, latest)
