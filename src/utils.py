import json
import logging
from datetime import datetime
from typing import Any

import pandas as pd
import requests

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def load_user_settings(path: str = "data/user_settings.json") -> dict:
    """Загружает пользовательские настройки из JSON-файла."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_transactions(path: str = "data/operations.xlsx") -> pd.DataFrame:
    """Считывает Excel-файл с транзакциями и возвращает DataFrame."""
    logger.info("Чтение файла транзакций: %s", path)
    df = pd.read_excel(path)
    # Приводим даты к datetime
    df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True, errors="coerce")
    df["Дата платежа"] = pd.to_datetime(df["Дата платежа"], dayfirst=True, errors="coerce")
    return df


def filter_by_date_range(df: pd.DataFrame, start: datetime, end: datetime) -> pd.DataFrame:
    """Фильтрует транзакции по диапазону дат (включительно)."""
    mask = (df["Дата операции"] >= start) & (df["Дата операции"] <= end)
    return df.loc[mask].copy()


def get_greeting(dt: datetime) -> str:
    """Возвращает приветствие в зависимости от времени суток."""
    hour = dt.hour
    if 6 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 18:
        return "Добрый день"
    elif 18 <= hour < 23:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def get_currency_rates(currencies: list[str]) -> list[dict[str, Any]]:
    """
    Получает курсы валют к рублю через API ЦБ РФ.
    Возвращает список словарей вида {"currency": "USD", "rate": 73.21}.
    """
    result = []
    try:
        url = "https://www.cbr-xml-daily.ru/daily_json.js"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        valutes = data.get("Valute", {})
        for cur in currencies:
            if cur in valutes:
                rate = float(valutes[cur]["Value"])
                result.append({"currency": cur, "rate": round(rate, 2)})
            else:
                logger.warning("Валюта %s не найдена в ответе API", cur)
                result.append({"currency": cur, "rate": 0.0})
    except Exception as e:
        logger.error("Ошибка при получении курсов валют: %s", e)
        # Возвращаем заглушки, чтобы структура ответа сохранялась
        for cur in currencies:
            result.append({"currency": cur, "rate": 0.0})
    return result


def get_stock_prices(stocks: list[str]) -> list[dict[str, Any]]:
    """
    Получает цены акций через yfinance (Yahoo Finance).
    """
    import yfinance as yf

    result = []
    for stock in stocks:
        try:
            ticker = yf.Ticker(stock)
            # Получаем последнюю цену закрытия
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = float(hist["Close"].iloc[-1])
                result.append({"stock": stock, "price": round(price, 2)})
            else:
                logger.warning("Акция %s: нет данных", stock)
                result.append({"stock": stock, "price": 0.0})
        except Exception as e:
            logger.error("Ошибка при получении цены акции %s: %s", stock, e)
            result.append({"stock": stock, "price": 0.0})
    return result


def df_to_json_records(df: pd.DataFrame) -> list[dict]:
    """Преобразует DataFrame в список словарей с сериализацией дат."""
    records = df.to_dict(orient="records")
    for rec in records:
        for key, value in rec.items():
            if isinstance(value, pd.Timestamp):
                rec[key] = value.strftime("%d.%m.%Y")
    return records
