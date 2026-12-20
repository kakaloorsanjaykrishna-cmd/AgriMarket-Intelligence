
from datetime import date, timedelta


def get_date_range(days: int):
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    return start_date, end_date


def get_forecast_target_date(
    origin_date: date,
    horizon: int
):
    return origin_date + timedelta(days=horizon)


def get_days_between(
    start_date: date,
    end_date: date
):
    return (end_date - start_date).days


def validate_date_range(
    start_date: date,
    end_date: date
):
    if start_date > end_date:
        raise ValueError(
            "Start date cannot be greater than end date"
        )

    return True
