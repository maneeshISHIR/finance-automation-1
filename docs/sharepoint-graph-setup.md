# SharePoint Graph Setup (Finance File Sync)

This setup lets you sync all Excel files from one SharePoint folder into local `INPUTS/`, then run ETL over each file.

## 1) Create Azure App Registration

1. Go to Azure Portal -> Azure Active Directory -> App registrations -> New registration.
2. Name it (example: `finance-automation-graph-sync`).
3. Supported account type: your organization only.
4. Register.

Save:
- `Application (client) ID` -> `MS_CLIENT_ID`
- `Directory (tenant) ID` -> `MS_TENANT_ID`

## 2) Create Client Secret

1. In app -> Certificates & secrets -> New client secret.
2. Copy value immediately.
3. Set as `MS_CLIENT_SECRET`.

## 3) API Permissions (Application)

In app -> API permissions -> Add a permission -> Microsoft Graph -> Application permissions:

- **`Files.Read.All`** (required for **OneDrive for Business** sync and file download)
- **`Sites.Read.All`** (only if using **SharePoint** site/drive paths)

Then click **Grant admin consent**.

## 3a) **No admin consent** — device code + your OneDrive (fast unblock)

Use this when application permissions show **“Not granted”** and you cannot click **Grant admin consent**.

1. In the same app registration: **Authentication** → turn on **Allow public client flows** → Save.
2. **API permissions** → **Add** → Microsoft Graph → **Delegated** (not Application):
   - **`Files.Read`** — you can usually consent yourself.
   - Remove or do **not** add `Sites.Read.All` unless IT already allows it; you do not need it for `/me/drive`.
3. In `.env`:

```env
GRAPH_AUTH_MODE=device_code
GRAPH_SYNC_MODE=onedrive_me
GRAPH_DEVICE_SCOPES=https://graph.microsoft.com/Files.Read
MS_TENANT_ID=...
MS_CLIENT_ID=...
# MS_CLIENT_SECRET=  # leave unset for device_code
ONEDRIVE_FOLDER_PATH=Finance/Automation   # folder under YOUR work OneDrive
SP_SYNC_TARGET_DIR=INPUTS
```

4. Put the Excel files in that folder in **your** OneDrive (copy from SharePoint in the browser if needed).
5. `pip install msal` (see `requirements.txt`), then run `python -m etl.sharepoint_sync`.

The terminal prints a code and URL; sign in, accept **Files.Read** — sync runs with **your** token.

**Re-authenticating:** The first run uses device code; later runs reuse a cached refresh token (default file: project `.cache/msal_graph_token.json`, gitignored). You only sign in again when that cache is deleted, scopes change, or Microsoft expires/revokes the session. Override with env `MSAL_TOKEN_CACHE_PATH` if needed.

**SharePoint library URL with the same drive id** may still work under device code if you only request `Files.Read` and you have access to that library; if Graph returns 403, use **onedrive_me** and copy files locally in OneDrive instead.

## 3b) OneDrive for Business (e.g. `mparihar@ishir.com`) — no SharePoint IDs

Use this when finance files live in **your work OneDrive**, not a SharePoint library.

In `.env`:

```env
GRAPH_SYNC_MODE=onedrive
MS_TENANT_ID=...
MS_CLIENT_ID=...
MS_CLIENT_SECRET=...
ONEDRIVE_USER_EMAIL=mparihar@ishir.com
# Path inside OneDrive from root (omit or empty = root)
ONEDRIVE_FOLDER_PATH=Finance/Input
SP_SYNC_TARGET_DIR=INPUTS
```

Then run `./shell-files/sync-sharepoint-and-run-etl.sh` as usual (it calls `python -m etl.sharepoint_sync`).

**Notes:**

- This is **OneDrive for Business** (Microsoft 365 work/school), not personal `@outlook.com` consumer OneDrive.
- The app uses **client credentials**; you do **not** need Graph Explorer working for automation.
- If sync fails with 403, confirm **Application** permission **`Files.Read.All`** has **admin consent**.

## 4) Get SharePoint Site and Drive IDs

Use Graph Explorer or API calls:

- Site:
  - `GET https://graph.microsoft.com/v1.0/sites/{hostname}:/sites/{site-name}`
  - Copy `id` -> `SP_SITE_ID`
- Drives (document libraries):
  - `GET https://graph.microsoft.com/v1.0/sites/{SP_SITE_ID}/drives`
  - Pick library drive `id` -> `SP_DRIVE_ID`

Set folder path inside that drive:
- Example: `Shared Documents/Finance/Input`
- Save as `SP_FOLDER_PATH`

## 5) Configure `.env`

Add:

```env
MS_TENANT_ID=...
MS_CLIENT_ID=...
MS_CLIENT_SECRET=...
SP_SITE_ID=...
SP_DRIVE_ID=...
SP_FOLDER_PATH=Shared Documents/Finance/Input
SP_SYNC_TARGET_DIR=INPUTS
```

## 6) Run sync + ETL

From repo root:

```bash
./shell-files/sync-sharepoint-and-run-etl.sh
```

What it does:
- Deletes existing local Excel files in `INPUTS/`
- Downloads all Excel files (`.xlsx`, `.xlsm`, `.xls`) from the configured SharePoint folder
- Runs ETL for each downloaded file

## Notes

- If SharePoint folder is empty, script exits with a clear message.
- ETL upsert logic is idempotent (`row_hash`), so reruns are safe.

## Troubleshooting: Graph **401** after token **200**

Your app got an access token, but Graph rejected the API call. Common causes:

1. **Application permissions not granted / not admin-consented**  
   In **App registration** → **API permissions**, you must have **Application** type rows such as **Files.Read.All** (and **Sites.Read.All** if you use SharePoint paths).  
   Click **Grant admin consent for \<tenant\>** and wait until status is **Granted for \<tenant\>**.

2. **Only Delegated permissions**  
   Graph Explorer uses *delegated* tokens. This sync uses **client credentials** (*application*). Delegated-only apps will get 401 on drive reads.

3. **Wrong tenant**  
   **MS_TENANT_ID** must be the directory that owns **ishir.sharepoint.com** / your site.

4. **Debug token roles**  
   Run once with `MS_GRAPH_DEBUG=1` — logs JWT `roles`. If `roles` is empty or missing **Files.Read.All**, fix API permissions and consent.

5. **Enterprise app disabled**  
   **Entra ID** → **Enterprise applications** → your app → **Properties** → ensure users/sign-in not blocking service use where applicable.
