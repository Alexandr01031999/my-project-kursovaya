from datetime import datetime

from src.utils import get_greeting
from src.services import investment_bank, search_transactions, search_phone_numbers


def test_get_greeting_morning():
    assert get_greeting(datetime(2024, 1, 1, 8, 0)) == "Доброе утро"


def test_get_greeting_day():
    assert get_greeting(datetime(2024, 1, 1, 14, 0)) == "Добрый день"


def test_get_greeting_evening():
    assert get_greeting(datetime(2024, 1, 1, 20, 0)) == "Добрый вечер"


def test_get_greeting_night():
    assert get_greeting(datetime(2024, 1, 1, 2, 0)) == "Доброй ночи"


def test_investment_bank():
    tx = [
        {"Дата операции": "2024-05-01", "Сумма операции": -1712},
        {"Дата операции": "2024-05-02", "Сумма операции": -100},
        {"Дата операции": "2024-06-01", "Сумма операции": -500},
    ]
    assert investment_bank("2024-05", tx, 50) == 38.0


def test_search_transactions_case_insensitive():
    tx = [
        {"Описание": "Лента", "Категория": "Супермаркеты"},
        {"Описание": "Ozon", "Категория": "Различные товары"},
    ]
    res = search_transactions(tx, "ЛЕНТА")
    assert "Лента" in res


def test_search_phone_numbers():
    tx = [
        {"Описание": "Я МТС +7 921 11-22-33"},
        {"Описание": "Обычная покупка"},
        {"Описание": "Тинькофф Мобайл 8 (900) 000-00-00"},
    ]
    res = search_phone_numbers(tx)
    assert "+7 921 11-22-33" in res
    assert "Обычная покупка" not in res
