"""DSO (Days Sales Outstanding) calculator -- balance sheet and countback methods."""

from typing import List, Dict
from datetime import date


def calculate_dso_balance_sheet(
    accounts_receivable: float,
    total_credit_sales: float,
    period_days: int = 30
) -> float:
    """DSO = (AR / Total Credit Sales) x Period Days. Lower is better."""
    if total_credit_sales <= 0:
        return 0.0
    return (accounts_receivable / total_credit_sales) * period_days


def calculate_dso_countback(monthly_data: List[Dict]) -> float:
    """Countback method -- more accurate for seasonal/fluctuating sales."""
    if not monthly_data:
        return 0.0

    total_ar = sum(m.get('outstanding', 0) for m in monthly_data)
    remaining_ar = total_ar
    dso = 0.0

    for month in monthly_data:
        sales = month.get('sales', 0)
        days = month.get('days', 30)

        if remaining_ar <= 0:
            break

        if remaining_ar >= sales:
            dso += days
            remaining_ar -= sales
        else:
            dso += (remaining_ar / sales) * days
            remaining_ar = 0

    return round(dso, 1)


def calculate_capital_unlocked(
    old_dso: float, 
    new_dso: float,
    annual_credit_sales: float
) -> float:
    """Capital freed up = (Old DSO - New DSO) x (Annual Sales / 365)."""
    if old_dso <= new_dso:
        return 0.0
    daily_sales = annual_credit_sales / 365
    return (old_dso - new_dso) * daily_sales


def get_dso_benchmark(industry: str = "manufacturing") -> dict:
    """Industry-standard DSO benchmarks for comparison."""
    benchmarks = {
        "manufacturing": {"excellent": 30, "good": 45, "average": 60, "poor": 90},
        "services": {"excellent": 25, "good": 40, "average": 55, "poor": 75},
        "retail": {"excellent": 15, "good": 25, "average": 35, "poor": 50},
        "technology": {"excellent": 35, "good": 50, "average": 65, "poor": 85},
    }
    return benchmarks.get(industry, benchmarks["manufacturing"])
