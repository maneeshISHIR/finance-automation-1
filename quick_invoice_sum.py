import pandas as pd


def normalize_month(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, (int, float)):
        # Map numeric month to full name
        try:
            month_num = int(value)
            if 1 <= month_num <= 12:
                return pd.Timestamp(year=2000, month=month_num, day=1).strftime("%B").lower()
        except Exception:
            return ""
    return str(value).strip().lower()


def main() -> None:
    file_path = r"C:\code\ishir\misc\finance-automation-1\INPUTS\Invoice Sheet Feb 26.xlsx"

    df = pd.read_excel(file_path, sheet_name=0)

    # Normalize filters
    year_col = df["Y - Inv."]
    month_col = df["M - Inv."].apply(normalize_month)

    year_matches = pd.to_numeric(year_col, errors="coerce") == 2026
    month_matches = month_col.isin(["february", "feb"])

    # Sum $$ for matching rows
    amount_col = pd.to_numeric(df["$$"], errors="coerce")
    total = amount_col[year_matches & month_matches].sum()

    print(f"Total $$ for 2026 February: {total:,.2f}")

    # Top grossing clients in February (descending)
    filtered = df.loc[year_matches & month_matches, ["Accounts", "$$"]].copy()
    filtered["$$"] = pd.to_numeric(filtered["$$"], errors="coerce").fillna(0)
    top_clients = (
        filtered.groupby("Accounts", dropna=False)["$$"]
        .sum()
        .sort_values(ascending=False)
    )

    print("\nTop grossing clients for February 2026:")
    for client, amount in top_clients.items():
        client_name = "<blank>" if pd.isna(client) or str(client).strip() == "" else str(client)
        print(f"{client_name}: {amount:,.2f}")


if __name__ == "__main__":
    main()
