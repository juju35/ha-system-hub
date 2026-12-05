"""Certificates (Security tab, Logins): when the certificates Home Assistant uses expire.

Read from the files of /ssl (Let's Encrypt, DuckDNS, a certificate of your own: *.pem, *.crt, *.cer, private keys
skipped) and the one the http integration serves (ssl_certificate), then the one shown at the external address when
it is an https address (what browsers and the companion app see, a reverse proxy's included). Each with its days
left; under the days set it is to watch, past it expired. Read with the rest of the tab, kept an hour.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import ssl
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

from cryptography import x509
from homeassistant.core import HomeAssistant
from homeassistant.util.ssl import get_default_no_verify_context

_LOGGER = logging.getLogger(__name__)

SSL_DIR: Final = Path("/ssl")
SUFFIXES: Final = (".pem", ".crt", ".cer")
# A file whose name says it holds a key, not a certificate
KEY_NAMES: Final = ("privkey", "private", ".key")
MAX_FILES: Final = 40
MAX_BYTES: Final = 512 * 1024
TIMEOUT: Final = 10
CONF_CERT_DAYS: Final = "certificate_days"
DEFAULT_CERT_DAYS: Final = 30


def describe(cert: x509.Certificate, now: datetime) -> dict[str, Any]:
    """A certificate's names, issuer and end, with its days left."""
    end = cert.not_valid_after_utc
    try:
        names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(
            x509.DNSName
        )
    except x509.ExtensionNotFound:
        names = []
    common = cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    issuer = cert.issuer.get_attributes_for_oid(x509.NameOID.ORGANIZATION_NAME) or cert.issuer.get_attributes_for_oid(
        x509.NameOID.COMMON_NAME
    )
    return {
        "names": list(names) if names else [str(common[0].value)] if common else [],
        "issuer": str(issuer[0].value) if issuer else None,
        "self_signed": cert.issuer == cert.subject,
        "not_after": end.isoformat(),
        "days": (end - now).days,
    }


def read_file(path: Path, now: datetime) -> dict[str, Any] | None:
    """The first certificate of a file (the server's own, before its chain); None when it holds none. Blocking."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    try:
        certs = (
            x509.load_pem_x509_certificates(data) if b"-----BEGIN" in data else [x509.load_der_x509_certificate(data)]
        )
    except ValueError:
        return None
    if not certs or is_ca(certs[0]):
        return None
    return describe(certs[0], now)


def is_ca(cert: x509.Certificate) -> bool:
    """A CA's certificate (a chain.pem, an intermediate): not a server's, its end is not the site's."""
    try:
        return bool(cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
    except x509.ExtensionNotFound:
        return False


def latest(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One certificate per set of names, the one that ends last (a renewal leaves the old one behind)."""
    best: dict[tuple[str, ...], dict[str, Any]] = {}
    for cert in found:
        key = tuple(sorted(cert["names"])) or (cert["where"],)
        if key not in best or cert["not_after"] > best[key]["not_after"]:
            best[key] = cert
    return list(best.values())


def read_files(paths: list[Path], now: datetime) -> list[dict[str, Any]]:
    """The certificates of /ssl and of the files given. Blocking."""
    files: list[Path] = []
    if SSL_DIR.is_dir():
        try:
            files = sorted(
                p
                for p in SSL_DIR.rglob("*")
                if p.is_file()
                and p.suffix.lower() in SUFFIXES
                and not any(k in p.name.lower() for k in KEY_NAMES)
                # certbot's archive/ keeps every past renewal; live/ links to the current one
                and "archive" not in p.relative_to(SSL_DIR).parts[:-1]
            )[:MAX_FILES]
        except OSError:
            files = []
    seen = {p.resolve() for p in files}
    files += [p for p in paths if p.is_file() and p.resolve() not in seen]
    read = ((path, read_file(path, now)) for path in files)
    return latest([{"source": "file", "where": str(path), **cert} for path, cert in read if cert is not None])


async def read_url(url: str, now: datetime) -> dict[str, Any] | None:
    """The certificate an https address shows (read even when it can't be verified, to tell its end)."""
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        return None
    # Never verified (its end is what is read): Home Assistant's context, made once, off the event loop
    context = get_default_no_verify_context()
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(parts.hostname, parts.port or 443, ssl=context, server_hostname=parts.hostname),
            TIMEOUT,
        )
    except (OSError, TimeoutError, ssl.SSLError) as err:
        _LOGGER.debug("Could not read the certificate of %s: %s", url, err)
        return None
    try:
        der = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
    finally:
        writer.close()
        with contextlib.suppress(OSError, ssl.SSLError):
            await writer.wait_closed()
    if not der:
        return None
    cert = x509.load_der_x509_certificate(der)
    return {
        "source": "url",
        "where": f"{parts.hostname}{f':{parts.port}' if parts.port else ''}",
        **describe(cert, now),
    }


def tone(days: int, warn_days: int) -> str:
    return "bad" if days < 0 else "warn" if days < warn_days else "good"


async def async_certificates(hass: HomeAssistant, warn_days: int) -> list[dict[str, Any]]:
    """Every certificate found, the one that expires first first, each with its tone."""
    now = datetime.now(UTC)
    served = getattr(getattr(hass, "http", None), "ssl_certificate", None)
    found = await hass.async_add_executor_job(read_files, [Path(served)] if served else [], now)
    if hass.config.external_url and (cert := await read_url(hass.config.external_url, now)) is not None:
        found.append(cert)
    for cert in found:
        cert["tone"] = tone(cert["days"], warn_days)
    return sorted(found, key=lambda c: c["days"])
