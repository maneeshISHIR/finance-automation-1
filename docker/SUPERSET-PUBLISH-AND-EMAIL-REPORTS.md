# Publishing and Email Reports from the Superset Dashboard

## What you can do today (current setup)

- **Share the dashboard**: Send the Superset URL (e.g. `http://localhost:8088`) to stakeholders. They log in (e.g. `admin` / `admin`) and open the finance dashboard.
- **Manual export**: From a chart or dashboard, use the UI to export data (e.g. CSV) or take a screenshot, then email or share manually.
- **Publishing** in the sense of “make viewable by others” is done by sharing the link and credentials (or creating more users in Superset).

Scheduled **email reports** (e.g. “send this dashboard every Monday at 9am”) are **not** available with the current Compose setup. They require extra services and config (see below).

---

## Enabling scheduled email reports

Superset can send **scheduled reports** (dashboard/chart by email) and **alerts** (notify when a metric crosses a threshold). To turn this on you need:

### 1. Redis and Celery

Reports run on a schedule via **Celery Beat** and **Celery workers**. You need:

- **Redis** – message broker and result backend for Celery.
- **Celery worker** – runs the report job (e.g. render chart, send email).
- **Celery Beat** – triggers scheduled tasks (e.g. “every Monday 9am”).

So in addition to `db` and `superset`, add a Redis service and 1–2 containers (worker + beat) that run Superset’s Celery app with the right config.

### 2. SMTP (outgoing email)

Superset must be able to send email. Configure in `superset_config.py` (or via env that your config reads), for example:

- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`
- `SMTP_MAIL_FROM` (sender address)
- `ENABLE_SCHEDULED_EMAIL_REPORTS = True`
- `ALERT_REPORTS_NOTIFICATION_DRY_RUN = False` (set to `False` so it actually sends; default is dry-run)

### 3. Headless browser (for chart/dashboard screenshots)

Report emails often include a **screenshot** of the chart or dashboard. That requires a headless browser in the worker (e.g. Chrome with Playwright, or Firefox with geckodriver). So the Celery worker image or command must install and run that browser; the default `apache/superset` image may not include it.

### 4. Superset config

Point Superset at Redis and Celery, e.g. in `superset_config.py`:

- `BROKER_URL = "redis://redis:6379/0"`
- `CELERY_RESULT_BACKEND = "redis://redis:6379/1"`
- Celery Beat schedule entries for `email_reports.schedule_hourly`, `alerts.schedule_check`, `reports.scheduler`, etc.

Then run:

- Superset app (current container)
- Redis
- Celery worker (and optionally a separate Celery beat process)

Official details: [Superset – Alerts and Reports](https://superset.apache.org/admin-docs/configuration/alerts-reports).

---

## Summary

| Capability              | Current setup | To enable |
|-------------------------|---------------|-----------|
| Publish / share dashboard | Yes – share URL and login | — |
| Manual export (CSV, screenshot) | Yes – from UI | — |
| Scheduled email reports | No | Redis + Celery (worker + beat) + SMTP + headless browser + config |
| Alerts (e.g. threshold email) | No | Same as above |

So: **publishing** (sharing the dashboard) works now; **email reports** require adding Redis, Celery, SMTP, and report-related config as above.
