#sales-automation

# sales-automation

Тестовое задание: расчёт `daily_by_sku.csv` по выгрузке `sales.csv`.

## Запуск

**Требования:** Python 3.10+, git.

```bash
# 1. Клонировать/распаковать репозиторий, перейти в папку
cd sales-automation

# 2. Виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Зависимости
pip install -r requirements.txt

# 4. Положить sales.csv в корень проекта

# 5. Запуск
python3 process_sales.py

# Результат: daily_by_sku.csv в корне проекта