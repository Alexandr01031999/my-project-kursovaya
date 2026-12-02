import logging
from datetime import datetime
from functools import wraps
from typing import Callable, Optional

import pandas as pd

logger = logging.getLogger(__name__)


def report_decorator(filename: Optional[str] = None) -> Callable:
    """
    Декоратор для функций-отчётов.
    Без параметра — пишет в файл по умолчанию.
    С параметром — пишет в указанный файл.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)

            # Имя файла
            if filename:
                out_name = filename
            else:
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                out_name = f"report_{func.__name__}_{ts}.json"

            # Сохраняем
            try:
                if isinstance(result, pd.DataFrame):
                    result.to_json(
                        out_name,
                        orient="records",
                        force_ascii=False,
                        indent=2,
                        date_format="iso",
                    )
                else:
                    with open(out_name, "w", encoding="utf-8") as f:
                        f.write(str(result))
                logger.info("Отчёт сохранён в %s", out_name)
            except Exception as e:
                logger.error("Ошибка сохранения отчёта: %s", e)

            return result

        return wrapper

    return decorator


def _prepare_df(
    transactions: pd.DataFrame, date: Optional[str]
) -> tuple[pd.DataFrame, datetime]:
    """Приводит даты и вычисляет начало периода (3 месяца назад)."""
    df = transactions.copy()
    df["Дата операции"] = pd.to_datetime(
        df["Дата операции"], dayfirst=True, errors="coerce"
    )
    if date:
        end_dt = pd.to_datetime(date, dayfirst=True)
    else:
        end_dt = pd.Timestamp.now()
    start_dt = end_dt - pd.DateOffset(months=3)
    mask = (df["Дата операции"] >= start_dt) & (df["Дата операции"] <= end_dt)
    return df.loc[mask].copy(), end_dt


@report_decorator()
def spending_by_category(
    transactions: pd.DataFrame,
    category: str,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Траты по заданной категории за последние три месяца."""
    df, _ = _prepare_df(transactions, date)
    df = df[(df["Категория"] == category) & (df["Сумма платежа"] < 0)].copy()
    df["abs_amount"] = df["Сумма платежа"].abs()
    return df[["Дата операции", "Категория", "abs_amount", "Описание"]]


@report_decorator()
def spending_by_weekday(
    transactions: pd.DataFrame,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Средние траты по дням недели за последние три месяца."""
    df, _ = _prepare_df(transactions, date)
    df = df[df["Сумма платежа"] < 0].copy()
    df["abs_amount"] = df["Сумма платежа"].abs()
    df["weekday"] = df["Дата операции"].dt.day_name()
    result = df.groupby("weekday")["abs_amount"].mean().reset_index()
    result.columns = ["weekday", "avg_spending"]
    return result.round(2)


@report_decorator()
def spending_by_workday(
    transactions: pd.DataFrame,
    date: Optional[str] = None,
) -> pd.DataFrame:
    """Средние траты в рабочий и выходной день за последние три месяца."""
    df, _ = _prepare_df(transactions, date)
    df = df[df["Сумма платежа"] < 0].copy()
    df["abs_amount"] = df["Сумма платежа"].abs()
    df["day_type"] = df["Дата операции"].dt.weekday.apply(
        lambda x: "рабочий" if x < 5 else "выходной"
    )
    result = df.groupby("day_type")["abs_amount"].mean().reset_index()
    result.columns = ["day_type", "avg_spending"]
    return result.round(2)
