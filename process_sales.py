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

def main(input_path: str, output_path: str) -> None:
  df = read_sales(input_path)
  print(f"Шаг 2 завершён: {len(df)} строк прочитано.")

if __name__ == "__main__":
  in_path = sys.argv[1] if len(sys.argv) > 1 else INPUT_PATH
  out_path = sys.argv[2] if len(sys.argv) > 2 else OUTPUT_PATH
  main(in_path, out_path)