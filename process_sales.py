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
    """Очистить и провалидировать строки.

    - обрезать пробелы в строковых полях;
    - статус привести к нижнему регистру;
    - нормализовать опечатку 'canceled' -> 'cancelled';
    - quantity/price привести к числам (невалидное -> NaN);
    - order_date привести к datetime (невалидное -> NaT);
    - отбросить строки с пустыми/битыми критичными полями;
    - отбросить строки с quantity <= 0 или price <= 0.
    """
    initial = len(df)
    dropped = {}

    for col in ["order_id", "order_date", "sku", "status"]:
        df[col] = df[col].str.strip()

    df["status"] = df["status"].str.lower()
    df["status"] = df["status"].replace({"canceled": "cancelled"})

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


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Оставить по одному вхождению на каждый order_id.

    keep="first" — оставляем первое вхождение в порядке файла.
    """
    before = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first").reset_index(drop=True)
    print(f"Строк до дедупликации:    {before}")
    print(f"  удалено дублей order_id: {before - len(df)}")
    print(f"Строк после дедупликации: {len(df)}")
    return df


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Сгруппировать по (sku, order_date).

    orders  — число уникальных order_id в группе (включая отменённые).
    revenue — сумма quantity*price только по заказам со статусом delivered.
    """
    orders = (
        df.groupby(["sku", "order_date"], as_index=False)["order_id"]
        .nunique()
        .rename(columns={"order_id": "orders"})
    )

    delivered = df[df["status"] == "delivered"].copy()
    delivered["line"] = delivered["quantity"] * delivered["price"]
    revenue = (
        delivered.groupby(["sku", "order_date"], as_index=False)["line"]
        .sum()
        .rename(columns={"line": "revenue"})
    )

    agg = orders.merge(revenue, on=["sku", "order_date"], how="left")
    agg["revenue"] = agg["revenue"].fillna(0.0)
    agg = agg.sort_values(["sku", "order_date"]).reset_index(drop=True)

    agg["orders"] = agg["orders"].astype(int)
    agg["revenue"] = agg["revenue"].astype(float)

    return agg


def check_invariants(df: pd.DataFrame, agg: pd.DataFrame) -> None:
    """Проверить, что результат агрегации сходится с очищенным входом."""
    assert (agg["orders"] >= 1).all(), "orders должен быть >= 1"
    assert (agg["revenue"] >= 0).all(), "revenue должен быть >= 0"
    assert agg["sku"].notna().all(), "пустой sku в результате"
    assert agg["order_date"].notna().all(), "пустая order_date в результате"
    assert not agg.duplicated(subset=["sku", "order_date"]).any(), \
        "дубли (sku, order_date) в результате"

    n_orders_in = int(df["order_id"].nunique())
    n_orders_out = int(agg["orders"].sum())
    assert n_orders_out == n_orders_in, (
        f"orders: сумма в результате {n_orders_out} != уникальных заказов {n_orders_in}"
    )

    delivered = df[df["status"] == "delivered"]
    revenue_in = float((delivered["quantity"] * delivered["price"]).sum())
    revenue_out = float(agg["revenue"].sum())
    assert abs(revenue_out - revenue_in) < 1e-6, (
        f"revenue: сумма в результате {revenue_out} != ожидаемой {revenue_in}"
    )

    n_groups = int(df.groupby(["sku", "order_date"]).ngroups)
    assert len(agg) == n_groups, (
        f"строк в результате {len(agg)} != уникальных групп (sku, date) {n_groups}"
    )

    print("Инварианты: OK")
    print(f"  сумма orders:  {n_orders_out} (уникальных заказов во входе: {n_orders_in})")
    print(f"  сумма revenue: {revenue_out:.2f} (по delivered во входе: {revenue_in:.2f})")
    print(f"  строк в agg:   {len(agg)} (уникальных групп во входе: {n_groups})")


def write_output(agg: pd.DataFrame, path: str) -> None:
    """Записать агрегированный результат в CSV.

    Колонки — ровно по ТЗ: sku, order_date, orders, revenue.
    order_date пишем в формате YYYY-MM-DD (как в исходной выгрузке).
    """
    out = agg.copy()
    out["order_date"] = out["order_date"].dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False, encoding="utf-8")
    print(f"Результат записан в {path}")
    print(f"  строк: {len(out)}")
    print(f"  сумма orders:  {int(out['orders'].sum())}")
    print(f"  сумма revenue: {float(out['revenue'].sum()):.2f}")


def main(input_path: str, output_path: str) -> None:
    df = read_sales(input_path)
    df = clean_sales(df)
    df = deduplicate(df)
    agg = aggregate(df)
    check_invariants(df, agg)
    write_output(agg, output_path)
    print(f"Шаг 6 завершён: {len(agg)} групп записано в {output_path}")


if __name__ == "__main__":
    in_path = sys.argv[1] if len(sys.argv) > 1 else INPUT_PATH
    out_path = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_PATH
    main(in_path, out_path)