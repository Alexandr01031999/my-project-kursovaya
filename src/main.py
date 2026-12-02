import logging
import json

from src.utils import load_transactions
from src.views import get_main_page_data, get_events_page_data

logging.basicConfig(level=logging.INFO)


def main() -> None:
    df = load_transactions()

    # Дата из диапазона данных (2018-01-01 — 2021-12-31)
    date_str = "2021-12-31 23:59:59"

    # Главная страница
    main_data = get_main_page_data(date_str, df)
    print(json.dumps(main_data, ensure_ascii=False, indent=2))

    # События (месяц)
    events = get_events_page_data(date_str, df, "M")
    print(json.dumps(events, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
