import pandas as pd

REQUIRED_COLUMNS = ["Date", "Description", "Category", "Amount"]
RISKY = ("+", "-", "=", "@", "\t", "\r")


def load_csv(source) -> pd.DataFrame:
    df = pd.read_csv(source)
    df.columns = df.columns.str.strip().str.title()

    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    df = df[REQUIRED_COLUMNS].copy()

    for col in ["Description", "Category"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
    df["Category"] = df["Category"].str.title().replace("", "Other")

    df["Date"] = pd.to_datetime(df["Date"], format="%Y-%m-%d", errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")

    df = df[df["Date"].notna() & (df["Amount"] > 0)].copy()
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
    return df.reset_index(drop=True)


def sanitize_cell(value: str) -> str:
    text = str(value).strip()
    if text and text[0] in RISKY:
        return f"'{text}"
    return text


def to_export(df: pd.DataFrame) -> bytes:
    safe = df.copy()
    for col in ["Date", "Description", "Category"]:
        safe[col] = safe[col].map(sanitize_cell)
    return safe.to_csv(index=False).encode("utf-8")