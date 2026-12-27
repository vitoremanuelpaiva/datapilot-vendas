from __future__ import annotations

import json
import os
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from src.metrics import (
    average_ticket_value,
    cancellation_fee,
    completed_orders,
    monthy_revenue,
    total_orders,
    total_revenue,
)

load_dotenv()

DEFAULT_MODEL = "openrouter/free"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "sales_summary",
            "description": "Retorna receita total, numero de pedidos, ticket medio e taxa de cancelamento.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "monthly_revenue",
            "description": "Retorna a receita mensal agrupada por mes.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "revenue_by_category",
            "description": "Retorna receita total e quantidade vendida por categoria.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


def _format_brl(value: float) -> str:
    formatted = f"{value:,.2f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def _revenue_by_category_df(df: pd.DataFrame) -> pd.DataFrame:
    valid = completed_orders(df)
    if valid.empty:
        return pd.DataFrame(columns=["categoria", "receita", "quantidade"])
    return (
        valid.groupby("categoria", as_index=False)
        .agg(receita=("receita", "sum"), quantidade=("quantidade", "sum"))
        .sort_values(by="receita", ascending=False)
    )


def _execute_tool(name: str, df: pd.DataFrame) -> dict[str, Any]:
    if name == "sales_summary":
        rev = float(total_revenue(df))
        orders = total_orders(df)
        ticket = float(average_ticket_value(df))
        cancel_pct = float(cancellation_fee(df))
        return {
            "receita_total": round(rev, 2),
            "pedidos": orders,
            "ticket_medio": round(ticket, 2),
            "taxa_cancelamento_pct": round(cancel_pct, 2),
        }

    if name == "monthly_revenue":
        monthly_df = monthy_revenue(df).copy()
        if "mes" in monthly_df.columns:
            monthly_df["mes"] = monthly_df["mes"].astype(str)
        return {"monthly_revenue": monthly_df.to_dict(orient="records")}

    if name == "revenue_by_category":
        by_cat = _revenue_by_category_df(df).copy()
        return {"revenue_by_category": by_cat.to_dict(orient="records")}

    return {"error": f"Ferramenta desconhecida: {name}"}


def _fallback_answer(question: str, df: pd.DataFrame) -> dict[str, Any]:
    q = question.lower()
    tools_used: list[str] = []
    payload: dict[str, Any] = {}

    if any(word in q for word in ("categoria", "categorias", "segmento", "produto")):
        tools_used.append("revenue_by_category (fallback)")
        payload["revenue_by_category"] = _execute_tool("revenue_by_category", df)

    if any(word in q for word in ("mes", "mês", "mensal", "evolucao", "evolução", "serie", "série")):
        tools_used.append("monthly_revenue (fallback)")
        payload["monthly_revenue"] = _execute_tool("monthly_revenue", df)

    if not tools_used or any(
        word in q for word in ("resumo", "receita", "pedido", "ticket", "cancelamento", "taxa")
    ):
        if "sales_summary (fallback)" not in tools_used:
            tools_used.insert(0, "sales_summary (fallback)")
        payload["sales_summary"] = _execute_tool("sales_summary", df)

    summary = payload.get("sales_summary") or _execute_tool("sales_summary", df)
    answer = (
        f"Modo local (sem OPENROUTER_API_KEY): receita de R$ {_format_brl(summary['receita_total'])}, "
        f"{summary['pedidos']} pedidos, ticket médio de R$ {_format_brl(summary['ticket_medio'])} "
        f"e cancelamento de {_format_brl(summary['taxa_cancelamento_pct'])}%."
    )

    return {
        "answer": answer,
        "tools_used": tools_used,
        "data": payload,
        "mode": "fallback",
    }


def ask_datapilot(
    question: str,
    df: pd.DataFrame,
    model: str = DEFAULT_MODEL,) -> dict[str, Any]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return _fallback_answer(question, df)

    client = OpenAI(
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
    )

    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "Você é o DataPilot, um assistente analítico de vendas. "
                "Sempre use as ferramentas disponíveis para consultar métricas antes de responder. "
                "Responda em português de forma clara e objetiva, sem inventar números."
            ),
        },
        {"role": "user", "content": question},
    ]

    tools_used: list[str] = []
    tool_outputs: dict[str, Any] = {}

    for _ in range(4):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
        )
        message = response.choices[0].message
        tool_calls = message.tool_calls or []

        if not tool_calls:
            return {
                "answer": message.content or "Sem resposta textual do modelo.",
                "tools_used": tools_used,
                "data": tool_outputs,
                "mode": "llm",
            }
        messages.append(
            {
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments or "{}",
                        },
                    }
                    for call in tool_calls
                ],
            }
        )

        for call in tool_calls:
            func_name = call.function.name
            result = _execute_tool(func_name, df)
            tools_used.append(f"{func_name} (llm)")
            tool_outputs[func_name] = result

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    fallback = _fallback_answer(question, df)
    fallback["tools_used"] = tools_used or fallback["tools_used"]
    fallback["mode"] = "fallback"
    return fallback