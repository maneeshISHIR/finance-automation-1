"""Sync Excel files from SharePoint or OneDrive (work/school) via Microsoft Graph into INPUTS/."""

from __future__ import annotations

import base64
import json
import logging
import os
import sys
from pathlib import Path
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# sharepoint | onedrive (app-only) | onedrive_me (/me/drive + device_code or user token)
_SYNC_MODE_SHAREPOINT = "sharepoint"
_SYNC_MODE_ONEDRIVE = "onedrive"
_SYNC_MODE_ONEDRIVE_ME = "onedrive_me"


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def _jwt_payload_unverified(access_token: str) -> dict:
    """Decode JWT payload without validating signature (debug / diagnostics only)."""
    try:
        parts = access_token.split(".")
        if len(parts) != 3:
            return {}
        payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:
        return {}


def _get_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "https://graph.microsoft.com/.default",
        "grant_type": "client_credentials",
    }
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(token_url, data=data)
        resp.raise_for_status()
        payload = resp.json()
    token = payload.get("access_token")
    if not token:
        raise RuntimeError("Unable to get Microsoft Graph access_token from token response.")
    if os.getenv("MS_GRAPH_DEBUG", "").strip().lower() in ("1", "true", "yes"):
        claims = _jwt_payload_unverified(token)
        logger.info(
            "MS_GRAPH_DEBUG token: aud=%s appid=%s roles=%s",
            claims.get("aud"),
            claims.get("appid"),
            claims.get("roles"),
        )
        if not claims.get("roles"):
            logger.info(
                "MS_GRAPH_DEBUG: empty 'roles' on app token — add APPLICATION permissions "
                "(e.g. Files.Read.All) and Grant admin consent in Azure."
            )
    return token


def _msal_token_cache_path() -> Path:
    """Persist delegated refresh tokens so you are not prompted every ETL run."""
    custom = os.getenv("MSAL_TOKEN_CACHE_PATH", "").strip()
    if custom:
        return Path(custom).expanduser()
    return Path(__file__).resolve().parent.parent / ".cache" / "msal_graph_token.json"


def _persist_msal_cache(cache: object, path: Path) -> None:
    if not getattr(cache, "has_state_changed", False):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(cache.serialize(), encoding="utf-8")


def _get_token_device_code(tenant_id: str, client_id: str) -> str:
    """
    Delegated token via device code (interactive browser sign-in).
    No client secret. Does NOT require admin consent for *application* permissions,
    but each *delegated* scope may still require admin (e.g. Sites.Read.All in many tenants).

    Tokens are cached on disk (default: ``.cache/msal_graph_token.json`` under the project root,
    or ``MSAL_TOKEN_CACHE_PATH``). Subsequent runs use silent refresh until the refresh token
    expires or is revoked—you only sign in again occasionally, not every ETL run.

    Azure: enable **Allow public client flows** on the app registration.
    Add delegated permissions (e.g. Files.Read; add Sites.Read.All only if SharePoint sync needs it).
    """
    try:
        from msal import PublicClientApplication, SerializableTokenCache
    except ImportError as e:
        raise RuntimeError(
            "GRAPH_AUTH_MODE=device_code requires msal. Run: pip install msal"
        ) from e

    scopes_raw = os.getenv("GRAPH_DEVICE_SCOPES", "").strip()
    if scopes_raw:
        scopes = [s for s in scopes_raw.split() if s]
    else:
        # Default: try SharePoint library as signed-in user; narrow to Files.Read only if admin blocks
        scopes = [
            "https://graph.microsoft.com/Files.Read",
            "https://graph.microsoft.com/Sites.Read.All",
        ]

    cache_path = _msal_token_cache_path()
    cache = SerializableTokenCache()
    if cache_path.exists():
        try:
            cache.deserialize(cache_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("MSAL cache load failed (%s); starting fresh sign-in.", exc)

    app = PublicClientApplication(
        client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        token_cache=cache,
    )

    accounts = app.get_accounts()
    result: dict | None = None
    if accounts:
        result = app.acquire_token_silent(scopes, account=accounts[0])
        if result and result.get("access_token"):
            logger.info("Microsoft Graph: using cached token (silent).")
            _persist_msal_cache(cache, cache_path)
            return result["access_token"]

    flow = app.initiate_device_flow(scopes=scopes)
    if "user_code" not in flow:
        raise RuntimeError(flow.get("error_description") or str(flow))
    print(flow["message"], flush=True)
    result = app.acquire_token_by_device_flow(flow)
    _persist_msal_cache(cache, cache_path)
    if "access_token" not in result:
        err = result.get("error_description") or result.get("error") or str(result)
        raise RuntimeError(
            f"Sign-in failed: {err}\n"
            "If admin must approve Sites.Read.All: use GRAPH_SYNC_MODE=onedrive_me and only "
            "GRAPH_DEVICE_SCOPES=https://graph.microsoft.com/Files.Read (sync from YOUR OneDrive), "
            "or ask IT to click **Grant admin consent** once for application permissions."
        )
    return result["access_token"]


def _acquire_graph_token() -> str:
    tenant_id = _require_env("MS_TENANT_ID")
    client_id = _require_env("MS_CLIENT_ID")
    auth_mode = os.getenv("GRAPH_AUTH_MODE", "client_secret").strip().lower()
    if auth_mode in ("device_code", "delegated", "interactive"):
        return _get_token_device_code(tenant_id, client_id)
    return _get_token(tenant_id, client_id, _require_env("MS_CLIENT_SECRET"))


def _normalize_sp_site_id(site_id: str) -> str:
    """
    Graph expects one encoded path segment, e.g. hostname:/sites/name.
    Strip accidental https:// prefix from .env pastes.
    """
    s = site_id.strip()
    if s.lower().startswith("https://"):
        s = s[8:]
    if s.lower().startswith("http://"):
        s = s[7:]
    # https://host/sites/X -> host:/sites/X
    if "/sites/" in s and ":" not in s.split("/")[0]:
        parts = s.split("/", 1)
        host = parts[0]
        rest = parts[1] if len(parts) > 1 else ""
        s = f"{host}:/{rest}" if rest else host
    return s


def _graph_path_segment(value: str) -> str:
    """URL-encode for a single Graph URL path segment (! : / etc. must not break the path)."""
    return quote(value, safe="")


def _graph_error_message(resp: httpx.Response) -> str:
    """Turn a failed Graph response into a short, actionable message (not a raw stack trace)."""
    code = ""
    message = ""
    try:
        data = resp.json()
        err = data.get("error") or {}
        code = (err.get("code") or "").strip()
        message = (err.get("message") or "").strip()
    except Exception:
        pass
    if not message:
        message = resp.text[:500] if resp.text else resp.reason_phrase or ""

    if resp.status_code == 404 or code in ("itemNotFound", "ResourceNotFound"):
        return (
            "SharePoint/OneDrive folder not found (404). Check SP_FOLDER_PATH matches the "
            "exact path under the library (names, spaces, e.g. '7 ISHIR POC/...'). "
            f"Graph said: {message or code or 'itemNotFound'}"
        )
    if resp.status_code == 403 or code == "accessDenied":
        return (
            "Access denied by Microsoft Graph (403). Grant application permission Files.Read.All "
            "(and Sites.Read.All for site discovery) plus admin consent. "
            f"Details: {message or code}"
        )
    if resp.status_code == 401:
        consent_hint = (
            "For app-only (client secret) calls, the Azure app needs Microsoft Graph "
            "**Application** permissions (not Delegated only), e.g. **Files.Read.All** "
            "and **Sites.Read.All** if you use SharePoint, then **Grant admin consent** for the tenant. "
            "Confirm **MS_TENANT_ID** is the tenant that owns this SharePoint site. "
            "If Graph returns a vague 'generalException', missing admin consent is the usual cause. "
            "Run with MS_GRAPH_DEBUG=1 to log token **roles** from the JWT. "
            "Verify the client secret is current and matches **MS_CLIENT_ID**."
        )
        return f"Microsoft Graph 401 — {consent_hint}Graph message: {message or code or 'none'}"
    if resp.status_code == 400:
        return (
            "Microsoft Graph rejected the request (400). Usually a bad URL or path segment — "
            "confirm SP_DRIVE_ID and SP_FOLDER_PATH. "
            f"Graph said: {message or code}"
        )
    return f"Microsoft Graph error HTTP {resp.status_code} {code}: {message}"


def _raise_for_graph_status(resp: httpx.Response) -> None:
    if resp.is_success:
        return
    logger.error("Graph HTTP %s: %s", resp.status_code, resp.text[:2000])
    raise RuntimeError(_graph_error_message(resp))


def _list_folder_items(token: str, site_id: str, drive_id: str, folder_path: str) -> list[dict]:
    """
    List children using /drives/{drive-id}/... only.

    Using sites/{{site}}/drives/{{encoded-id}}/root:/path: with URL-encoded drive ids
    breaks OData (error: Resource not found for the segment 'root:'). When you already
    have a drive id from Graph, /drives/{{id}}/... is the stable form. Keep ! unencoded.
    """
    _ = site_id  # optional for future; discovery uses site, listing uses drive id only
    drive_raw = drive_id.strip()
    clean_path = folder_path.strip().strip("/")
    base = "https://graph.microsoft.com/v1.0/drives"
    # Empty path = document library root
    if not clean_path:
        url = f"{base}/{drive_raw}/root/children"
    else:
        path_seg = quote(clean_path, safe="/")
        url = f"{base}/{drive_raw}/root:/{path_seg}:/children"
    headers = {"Authorization": f"Bearer {token}"}
    items: list[dict] = []
    params = {"$top": "999"}
    with httpx.Client(timeout=30.0) as client:
        while url:
            resp = client.get(url, headers=headers, params=params if "?" not in url else None)
            params = None  # only first request; @odata.nextLink is full URL
            _raise_for_graph_status(resp)
            payload = resp.json()
            items.extend(payload.get("value", []))
            url = payload.get("@odata.nextLink")
    return items


def _onedrive_user_segment(upn: str) -> str:
    """Encode UPN for use in Graph URL path (handles special chars safely)."""
    return quote(upn, safe="")


def _list_me_drive_folder_items(token: str, folder_path: str) -> list[dict]:
    """List children under signed-in user's OneDrive (/me/drive). Works with delegated Files.Read."""
    clean_path = folder_path.strip().strip("/")
    base = "https://graph.microsoft.com/v1.0/me/drive"
    if not clean_path:
        url = f"{base}/root/children"
    else:
        path_seg = quote(clean_path, safe="/")
        url = f"{base}/root:/{path_seg}:/children"
    headers = {"Authorization": f"Bearer {token}"}
    items: list[dict] = []
    params = {"$top": "999"}
    with httpx.Client(timeout=30.0) as client:
        while url:
            resp = client.get(url, headers=headers, params=params if "?" not in url else None)
            params = None
            _raise_for_graph_status(resp)
            payload = resp.json()
            items.extend(payload.get("value", []))
            url = payload.get("@odata.nextLink")
    return items


def _list_onedrive_folder_items(token: str, user_upn: str, folder_path: str) -> list[dict]:
    """List children of a folder in the user's OneDrive for Business (work account)."""
    user_seg = _onedrive_user_segment(user_upn)
    clean_path = folder_path.strip().strip("/")
    if not clean_path:
        url = f"https://graph.microsoft.com/v1.0/users/{user_seg}/drive/root/children?$top=999"
    else:
        path_seg = quote(clean_path, safe="/")
        url = f"https://graph.microsoft.com/v1.0/users/{user_seg}/drive/root:/{path_seg}:/children?$top=999"
    headers = {"Authorization": f"Bearer {token}"}
    items: list[dict] = []
    with httpx.Client(timeout=30.0) as client:
        while url:
            resp = client.get(url, headers=headers)
            _raise_for_graph_status(resp)
            payload = resp.json()
            items.extend(payload.get("value", []))
            url = payload.get("@odata.nextLink")
    return items


def _sync_mode() -> str:
    raw = os.getenv("GRAPH_SYNC_MODE", "").strip().lower()
    if raw in (_SYNC_MODE_SHAREPOINT, _SYNC_MODE_ONEDRIVE, _SYNC_MODE_ONEDRIVE_ME):
        return raw
    # Auto: OneDrive if user UPN/email set, else SharePoint
    if os.getenv("ONEDRIVE_USER_UPN", "").strip() or os.getenv("ONEDRIVE_USER_EMAIL", "").strip():
        return _SYNC_MODE_ONEDRIVE
    return _SYNC_MODE_SHAREPOINT


def _onedrive_user_from_env() -> str:
    upn = os.getenv("ONEDRIVE_USER_UPN", "").strip()
    if upn:
        return upn
    return _require_env("ONEDRIVE_USER_EMAIL")


def _is_excel(filename: str) -> bool:
    lower = filename.lower()
    return lower.endswith(".xlsx") or lower.endswith(".xlsm") or lower.endswith(".xls")


def _download_excels_to_inputs(items: list[dict], target_dir: str) -> list[Path]:
    files = [i for i in items if i.get("file") and _is_excel(i.get("name", ""))]
    target = Path(target_dir)
    target.mkdir(parents=True, exist_ok=True)
    for old in target.glob("*.xls*"):
        old.unlink(missing_ok=True)
    downloaded: list[Path] = []
    with httpx.Client(timeout=60.0) as client:
        for item in files:
            name = item["name"]
            download_url = item.get("@microsoft.graph.downloadUrl")
            if not download_url:
                continue
            out_path = target / name
            r = client.get(download_url)
            r.raise_for_status()
            out_path.write_bytes(r.content)
            downloaded.append(out_path)
            logger.info("Downloaded %s", out_path)
    return downloaded


def sync_sharepoint_folder_to_inputs() -> list[Path]:
    """
    Sync all Excel files from configured SharePoint folder into local INPUTS directory.
    Existing local Excel files in target folder are removed first.

    Auth: ``GRAPH_AUTH_MODE=client_secret`` (default, needs app permissions + admin consent) or
    ``GRAPH_AUTH_MODE=device_code`` (delegated; user signs in — often works for libraries you
    can open in the browser with only ``Files.Read`` if you trim ``GRAPH_DEVICE_SCOPES``).
    """
    # Site id optional if you already have SP_DRIVE_ID (listing uses /drives/{id} only).
    site_id = os.getenv("SP_SITE_ID", "").strip()
    drive_id = _require_env("SP_DRIVE_ID")
    folder_path = os.getenv("SP_FOLDER_PATH", "").strip()
    target_dir = os.getenv("SP_SYNC_TARGET_DIR", "INPUTS").strip() or "INPUTS"

    token = _acquire_graph_token()
    items = _list_folder_items(token, site_id, drive_id, folder_path)
    return _download_excels_to_inputs(items, target_dir)


def sync_me_onedrive_folder_to_inputs() -> list[Path]:
    """
    Sync Excel from the **signed-in user's** work OneDrive using ``/me/drive`` (delegated).

    Fastest path when **admin has not consented** application permissions: set
    ``GRAPH_AUTH_MODE=device_code``, ``GRAPH_SYNC_MODE=onedrive_me``, add delegated **Files.Read**
    on the app, enable **Allow public client flows**, copy workbooks into *your* OneDrive folder,
    set ``ONEDRIVE_FOLDER_PATH``, run sync — you consent in the browser when prompted.

    No ``SP_DRIVE_ID`` / SharePoint IDs required.
    """
    folder_path = os.getenv("ONEDRIVE_FOLDER_PATH", os.getenv("SP_FOLDER_PATH", "")).strip()
    target_dir = os.getenv("SP_SYNC_TARGET_DIR", "INPUTS").strip() or "INPUTS"
    token = _acquire_graph_token()
    items = _list_me_drive_folder_items(token, folder_path)
    return _download_excels_to_inputs(items, target_dir)


def sync_onedrive_folder_to_inputs() -> list[Path]:
    """
    Sync Excel files from a folder in a work/school user's OneDrive for Business.

    Requires app registration **Application** permission **Files.Read.All** (+ admin consent).
    User must exist in the tenant (mparihar@ishir.com is fine as UPN).
    """
    tenant_id = _require_env("MS_TENANT_ID")
    client_id = _require_env("MS_CLIENT_ID")
    client_secret = _require_env("MS_CLIENT_SECRET")
    user_upn = _onedrive_user_from_env()
    folder_path = os.getenv("ONEDRIVE_FOLDER_PATH", os.getenv("SP_FOLDER_PATH", "")).strip()
    target_dir = os.getenv("SP_SYNC_TARGET_DIR", "INPUTS").strip() or "INPUTS"

    token = _get_token(tenant_id, client_id, client_secret)
    items = _list_onedrive_folder_items(token, user_upn, folder_path)
    return _download_excels_to_inputs(items, target_dir)


def sync_graph_folder_to_inputs() -> list[Path]:
    """SharePoint vs OneDrive based on GRAPH_SYNC_MODE or env auto-detect."""
    mode = _sync_mode()
    if mode == _SYNC_MODE_ONEDRIVE:
        return sync_onedrive_folder_to_inputs()
    if mode == _SYNC_MODE_ONEDRIVE_ME:
        return sync_me_onedrive_folder_to_inputs()
    return sync_sharepoint_folder_to_inputs()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    mode = _sync_mode()
    files = sync_graph_folder_to_inputs()
    if mode == _SYNC_MODE_ONEDRIVE:
        label = "OneDrive"
    elif mode == _SYNC_MODE_ONEDRIVE_ME:
        label = "OneDrive (/me)"
    else:
        label = "SharePoint"
    if not files:
        print(
            f"{label} sync: folder listed OK, but no Excel (.xlsx/.xlsm/.xls) files found. "
            "If the SharePoint folder is empty, add files or expect this message — not an error."
        )
        return
    print(f"{label} sync complete. Downloaded {len(files)} files:")
    for p in files:
        print(f"- {p}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print(f"Sync failed: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error")
        print(f"Sync failed: {e}", file=sys.stderr)
        sys.exit(1)
