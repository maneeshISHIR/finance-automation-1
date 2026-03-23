# Superset: client filter (default “all”) + dashboard / company colors

## 1) Client name filter for “Client revenue trend”

**Goal:** A filter on **`account`** (client) that only drives the **Client revenue trend** chart, and behaves like **“everything included”** until the user narrows it.

### How “default = all” works in Superset

- Native filters do **not** always offer “every checkbox pre-ticked” on first load.
- The usual equivalent is: **no filter applied** until the user picks something → SQL has **no `WHERE account IN (...)`** → chart shows **all clients combined** (your trend chart has **no** `account` dimension, so you get **one line**: total per `period_date` across everyone).
- That is usually what people want for “all selected” for a **single aggregated** trend line.

### Steps (Superset 3.x)

1. Open the dashboard → **Edit dashboard** (pencil).
2. **+** → **Filter** / **Native filter** → **Filter**.
3. **Dataset** → **`v_client_revenue`** (your **Client revenue** dataset).
4. **Column** → **`account`**.
5. **Filter type** → **Value** → **Multiple values** / **Select** (multi-select if users may pick several clients).
6. **Scoping:** under **Scoping** / **Charts**, **enable only** the chart **Client revenue trend** (turn **off** other charts for this filter).
7. **Default:** leave **default value empty** and turn **off** “Filter requires value” / **Required** (if you see it) so the dashboard loads **without** restricting `account`.
8. **Save** the filter → **Save** the dashboard.

**If you want one line per client when “all” is selected:** that is a **different chart** (add **`account`** as a **dimension** / series and accept many lines, or cap to top N in SQL). The usual “meaningful” trend is: **pick one client** in the filter → single line for that client.

---

## 2) What are “CSS templates”?

In Superset, **dashboard CSS** is **custom CSS** applied to **one dashboard** (not a separate file type in the repo). Older docs sometimes say “CSS template” for the same idea: a block of CSS you paste so headers, background, or chart chrome match your brand.

**Where:** Dashboard → **Edit dashboard** → **⋯** (top right) → **Edit properties** / **Edit CSS** / **CSS** (label varies by version). Paste CSS → **Save**.

**Scope:** Only that dashboard unless you duplicate the CSS elsewhere.

**Global theme (whole Superset):** possible via `superset_config.py` and theming hooks, but it is **version-specific** and heavier than dashboard CSS. For a POC, **per-dashboard CSS** is fastest.

---

## 3) Company colors on the dashboard (copy-paste starter)

Replace the hex values with your brand palette.

```css
/* Dashboard background */
.dashboard-content {
  background: #f5f7fa;
}

/* Chart header bars (class names can differ slightly by version) */
.slice-header {
  background: #0d47a1;
  color: #ffffff;
}

/* Primary accent for links / focus (best-effort) */
.dashboard a {
  color: #1565c0;
}

/* Native filter panel */
.dashboard .filter-bar,
.dashboard [data-test="filter-bar"] {
  background: #ffffff;
  border-bottom: 2px solid #0d47a1;
}
```

**Tips:**

- After pasting, if **nothing changes**, open browser **DevTools → Inspect** on a chart title and adjust selectors (Superset/Ant Design classes change between releases).
- Prefer **small** overrides (headers, filter bar, background). Avoid breaking chart **legends** or **tooltips** with aggressive `color: !important` on all elements.
- **Dark mode:** if you use Superset dark theme, swap light backgrounds for dark (`#121212`) and light text.

---

## 4) Optional: logo / title

Some teams add a **Markdown** or **Text** dashboard component at the top with the company name and hex-colored HTML (`<span style="color:#0d47a1;font-weight:bold">ISHIR</span>`). That is quick and does not depend on CSS selectors.
