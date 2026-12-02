import json
import logging
import re
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


# ---------- Выгодные категории повышенного кешбэка ----------
def profitable_cashback_categories(data: pd.DataFrame, year: int, month: int) -> str:
    """
    Анализ выгодности категорий повышенного кешбэка.
    :param data: DataFrame с транзакциями
    :param year: год
    :param month: месяц
    :return: JSON-строка вида {"Категория": кешбэк, ...}
    """
    df = data.copy()
    df["Дата операции"] = pd.to_datetime(df["Дата операции"], errors="coerce")
    mask = (df["Дата операции"].dt.year == year) & (df["Дата операции"].dt.month == month)
    month_df = df.loc[mask].copy()

    # Берём только расходные операции
    month_df = month_df[month_df["Сумма платежа"] < 0].copy()
    month_df["abs_amount"] = month_df["Сумма платежа"].abs()

    # Кешбэк 1% от суммы (можно изменить логику)
    if month_df.empty:
        return json.dumps({}, ensure_ascii=False)

    grouped = month_df.groupby("Категория")["abs_amount"].sum()
    cashback = grouped.apply(lambda x: round(float(x) * 0.01, 2))
    result = cashback.sort_values(ascending=False).to_dict()
    result = {str(k): float(v) for k, v in result.items()}
    return json.dumps(result, ensure_ascii=False, indent=2)


# ---------- Инвесткопилка ----------
def investment_bank(month: str, transactions: list[dict[str, Any]], limit: int) -> float:
    """
    Сумма, которую удалось бы отложить в «Инвесткопилку».
    :param month: 'YYYY-MM'
    :param transactions: список словарей с полями 'Дата операции', 'Сумма операции'
    :param limit: шаг округления (10, 50, 100)
    :return: сумма отложенных средств
    """
    total = 0.0
    for tx in transactions:
        date_str = str(tx.get("Дата операции", ""))
        if not date_str.startswith(month):
            continue
        amount = float(tx.get("Сумма операции", 0))
        if amount >= 0:
            continue  # только расходы
        abs_amount = abs(amount)
        # Округление вверх до кратного limit
        rounded = ((abs_amount + limit - 1) // limit) * limit
        total += rounded - abs_amount
    return round(total, 2)


# ---------- Простой поиск ----------
def search_transactions(transactions: list[dict[str, Any]], query: str) -> str:
    """
    Поиск по подстроке в описании или категории (без учёта регистра).
    :return: JSON-строка со списком найденных транзакций
    """
    q = query.lower()
    result = [
        tx for tx in transactions
        if q in str(tx.get("Описание", "")).lower()
        or q in str(tx.get("Категория", "")).lower()
    ]
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


# ---------- Поиск по телефонным номерам ----------
PHONE_PATTERN = re.compile(
    r"(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{2,3}[\s\-]?\d{2}[\s\-]?\d{2}"
    r"|\+7\d{10}"
    r"|8\d{10}"
)


def search_phone_numbers(transactions: list[dict[str, Any]]) -> str:
    """Возвращает JSON с транзакциями, содержащими мобильные номера в описании."""
    result = [
        tx for tx in transactions
        if PHONE_PATTERN.search(str(tx.get("Описание", "")))
    ]
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


# ---------- Поиск переводов физическим лицам ----------
PERSON_PATTERN = re.compile(r"\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.")


def search_transfers_to_individuals(transactions: list[dict[str, Any]]) -> str:
    """
    Переводы физлицам: категория «Переводы» и в описании есть имя и первая буква фамилии с точкой.
    """
    result = [
        tx for tx in transactions
        if str(tx.get("Категория", "")) == "Переводы"
        and PERSON_PATTERN.search(str(tx.get("Описание", "")))
    ]
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)
