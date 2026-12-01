"""Расчёт daily_by_sku.csv по sales.csv."""

import sys

import pandas as pd

INPUT_PATH = "sales.csv"
OUTPUT_PATH = "daily_by_sku.csv"

EXPECTED_COLUMNS = {"order_id", "order_date", "sku", "quantity", "price", "status"}


def read_sales(path: str) -> pd.DataFrame:
    """Прочитать sales.csv и проверить наличие обязательных колонок."""
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"В файле нет обязательных колонок: {sorted(missing)}")
    print(f"Прочитано строк: {len(df)}")
    print(f"Колонки: {list(df.columns)}")
    return df


def clean_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Очистить и провалидировать строки."""
    initial = len(df)
    dropped = {}

    for col in ["order_id", "order_date", "sku", "status"]:
        df[col] = df[col].str.strip()

    df["status"] = df["status"].str.lower()

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    critical = ["order_id", "order_date", "sku", "quantity", "price", "status"]
    mask_bad_critical = df[critical].isna().any(axis=1)
    dropped["пустые/битые критичные поля"] = int(mask_bad_critical.sum())
    df = df[~mask_bad_critical]

    mask_nonpositive = (df["quantity"] <= 0) | (df["price"] <= 0)
    dropped["quantity<=0 или price<=0"] = int(mask_nonpositive.sum())
    df = df[~mask_nonpositive]

    print(f"Строк до очистки:    {initial}")
    for reason, cnt in dropped.items():
        print(f"  отброшено ({reason}): {cnt}")
    print(f"Строк после очистки: {len(df)}")
    print(f"Уникальные статусы:  {sorted(df['status'].unique().tolist())}")

    return df.reset_index(drop=True)


def main(input_path: str, output_path: str) -> None:
    df = read_sales(input_path)
    df = clean_sales(df)
    print(f"Шаг 3 завершён: {len(df)} строк после очистки.")


if __name__ == "__main__":
    in_path = sys.argv[1] if len(sys.argv) > 1 else INPUT_PATH
    out_path = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_PATH
    main(in_path, out_path)
