import logging
from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from src.utils import (
    load_user_settings,
    filter_by_date_range,
    get_greeting,
    get_currency_rates,
    get_stock_prices,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Вспомогательные функции диапазонов дат
# ---------------------------------------------------------------------------
def _month_range(dt: datetime) -> tuple[datetime, datetime]:
    """Диапазон с начала месяца по указанную дату."""
    start = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start, dt


def _week_range(dt: datetime) -> tuple[datetime, datetime]:
    """Диапазон недели, на которую приходится дата (пн–вс)."""
    start = dt - timedelta(days=dt.weekday())
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=6, hours=23, minutes=59, seconds=59)
    return start, end


def _year_range(dt: datetime) -> tuple[datetime, datetime]:
    """Диапазон с начала года по указанную дату."""
    start = dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return start, dt


def _all_range(dt: datetime) -> tuple[datetime, datetime]:
    """Все данные до указанной даты."""
    return datetime(1900, 1, 1), dt


# ---------------------------------------------------------------------------
# Главная страница
# ---------------------------------------------------------------------------
def get_main_page_data(date_str: str, df: pd.DataFrame) -> dict[str, Any]:
    """
    Главная страница.
    :param date_str: строка даты/времени 'YYYY-MM-DD HH:MM:SS'
    :param df: датафрейм с транзакциями
    :return: JSON-ответ
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    start, end = _month_range(dt)
    filtered = filter_by_date_range(df, start, end)

    settings = load_user_settings()

    # Приветствие
    greeting = get_greeting(dt)

    # ---------- Карты ----------
    # По заданию: кешбэк = 1 рубль на каждые 100 рублей расходов.
    # Колонку «Кэшбэк» из файла не используем — считаем сами.
    cards_data = []
    if "Номер карты" in filtered.columns:
        expenses = filtered[filtered["Сумма платежа"] < 0].copy()
        expenses["abs_amount"] = expenses["Сумма платежа"].abs()
        if not expenses.empty:
            grouped = (
                expenses.groupby("Номер карты")["abs_amount"]
                .sum()
                .reset_index()
            )
            for _, row in grouped.iterrows():
                last_digits = str(row["Номер карты"]).replace("*", "").strip()[-4:]
                if not last_digits:
                    continue
                total_spent = round(float(row["abs_amount"]), 2)
                cashback = round(total_spent / 100, 2)
                cards_data.append(
                    {
                        "last_digits": last_digits,
                        "total_spent": total_spent,
                        "cashback": cashback,
                    }
                )

    # ---------- Топ-5 транзакций по сумме платежа ----------
    top_transactions = []
    if not filtered.empty:
        tmp = filtered.copy()
        tmp["abs_amount"] = tmp["Сумма платежа"].abs()
        top = tmp.sort_values("abs_amount", ascending=False).head(5)
        for _, row in top.iterrows():
            top_transactions.append(
                {
                    "date": row["Дата операции"].strftime("%d.%m.%Y"),
                    "amount": round(float(row["Сумма платежа"]), 2),
                    "category": row.get("Категория", ""),
                    "description": row.get("Описание", ""),
                }
            )

    # ---------- Курсы валют и акции ----------
    currency_rates = get_currency_rates(settings.get("user_currencies", []))
    stock_prices = get_stock_prices(settings.get("user_stocks", []))

    return {
        "greeting": greeting,
        "cards": cards_data,
        "top_transactions": top_transactions,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }


# ---------------------------------------------------------------------------
# Страница «События»
# ---------------------------------------------------------------------------
def get_events_page_data(
    date_str: str,
    df: pd.DataFrame,
    range_type: str = "M",
) -> dict[str, Any]:
    """
    Страница «События».
    :param date_str: 'YYYY-MM-DD HH:MM:SS'
    :param df: датафрейм
    :param range_type: 'W' | 'M' | 'Y' | 'ALL'
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    range_type = range_type.upper()
    if range_type == "W":
        start, end = _week_range(dt)
    elif range_type == "Y":
        start, end = _year_range(dt)
    elif range_type == "ALL":
        start, end = _all_range(dt)
    else:  # M по умолчанию
        start, end = _month_range(dt)

    filtered = filter_by_date_range(df, start, end)
    settings = load_user_settings()

    # ---------- Расходы ----------
    expenses_df = filtered[filtered["Сумма платежа"] < 0].copy()
    expenses_df["abs_amount"] = expenses_df["Сумма платежа"].abs()

    if not expenses_df.empty:
        total_expenses = int(round(expenses_df["abs_amount"].sum()))
    else:
        total_expenses = 0

    # Категории «Наличные» и «Переводы» — отдельно
    transfers_cash_categories = {"Наличные", "Переводы"}
    if not expenses_df.empty:
        cat_sums = (
            expenses_df.groupby("Категория")["abs_amount"]
            .sum()
            .sort_values(ascending=False)
        )
    else:
        cat_sums = pd.Series(dtype=float)

    transfers_cash = []
    main_categories = []
    for cat, val in cat_sums.items():
        item = {"category": str(cat), "amount": int(round(val))}
        if str(cat) in transfers_cash_categories:
            transfers_cash.append(item)
        else:
            main_categories.append(item)

    # Топ-7 + «Остальное»
    top7 = main_categories[:7]
    rest = main_categories[7:]
    if rest:
        rest_sum = sum(item["amount"] for item in rest)
        top7.append({"category": "Остальное", "amount": rest_sum})

    # Сортировка «Переводы и наличные» по убыванию
    transfers_cash.sort(key=lambda x: x["amount"], reverse=True)

    # ---------- Поступления ----------
    income_df = filtered[filtered["Сумма платежа"] > 0].copy()

    if not income_df.empty:
        total_income = int(round(income_df["Сумма платежа"].sum()))
    else:
        total_income = 0

    income_main = []
    if not income_df.empty:
        inc_sums = (
            income_df.groupby("Категория")["Сумма платежа"]
            .sum()
            .sort_values(ascending=False)
        )
        for cat, val in inc_sums.items():
            income_main.append(
                {"category": str(cat), "amount": int(round(val))}
            )

    # ---------- Курсы валют и акции ----------
    currency_rates = get_currency_rates(settings.get("user_currencies", []))
    stock_prices = get_stock_prices(settings.get("user_stocks", []))

    return {
        "expenses": {
            "total_amount": total_expenses,
            "main": top7,
            "transfers_and_cash": transfers_cash,
        },
        "income": {
            "total_amount": total_income,
            "main": income_main,
        },
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
