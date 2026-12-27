from decimal import Decimal
import pandas as pd


def completed_orders(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    return df[df["status"] == "concluido"].copy()


def total_revenue(df: pd.DataFrame) -> Decimal:
    validos = completed_orders(df)
    if validos.empty:
        return Decimal("0.00")
    return Decimal(str(round(float(validos["receita"].sum()), 2)))


def total_orders(df: pd.DataFrame) -> int:
    validos = completed_orders(df)
    if validos.empty:
        return 0
    return int(validos["pedido_id"].nunique())


def product_sold(df: pd.DataFrame) -> int:
    validos = completed_orders(df)
    if validos.empty:
        return 0
    return int(validos["quantidade"].sum())


def unique_clients(df: pd.DataFrame) -> int:
    validos = completed_orders(df)
    if validos.empty:
        return 0
    return int(validos["client_id"].nunique())


def average_ticket_value(df: pd.DataFrame) -> Decimal:
    orders = total_orders(df)
    if orders == 0:
        return Decimal("0.00")
    return total_revenue(df) / Decimal(orders)


def cancellation_fee(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    total = df["pedido_id"].nunique()
    cancelled = df.loc[df["status"] == "cancelado", "pedido_id"].nunique()
    return round((cancelled / total) * 100, 2) if total else 0.0


def monthy_revenue(df: pd.DataFrame) -> pd.DataFrame:
    valid = completed_orders(df)
    if valid.empty:
        return pd.DataFrame(columns=["mes", "receita"])
    return (
        valid.groupby("mes", as_index=False)[["receita"]]
        .sum()
        .sort_values(by="mes")
    )