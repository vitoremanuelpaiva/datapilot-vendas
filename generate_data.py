import os
import random
from datetime import datetime, timedelta
import pandas as pd


def main():
    random.seed(42)
    os.makedirs("data", exist_ok=True)

    categories = ["Eletronicos", "Acessorios", "Casa", "Escritorio", "Games"]
    statuses = ["concluido", "concluido", "concluido", "pendente", "cancelado"]
    prices = {
        "Eletronicos": (350.0, 2800.0),
        "Acessorios": (40.0, 280.0),
        "Casa": (60.0, 900.0),
        "Escritorio": (80.0, 1400.0),
        "Games": (120.0, 650.0),
    }

    start_date = datetime(2026, 1, 5)
    rows = []

    for i in range(1, 261):
        order_id = f"PED-{i:04d}"
        client_id = f"CLI-{random.randint(1, 85):03d}"
        category = random.choice(categories)
        min_p, max_p = prices[category]
        unit_price = round(random.uniform(min_p, max_p), 2)
        quantity = random.randint(1, 5)
        days_offset = random.randint(0, 320)
        order_date = (start_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")

        # Mistura maiúsculas/espaços de propósito para testar o preprocess.py
        raw_status = random.choice(statuses)
        if i % 17 == 0:
            raw_status = f"  {raw_status.upper()} "

        rows.append(
            {
                "pedido_id": order_id,
                "data": order_date,
                "client_id": client_id,
                "categoria": category,
                "quantidade": quantity,
                "preco_unitario": unit_price,
                "status": raw_status,
            }
        )

    df = pd.DataFrame(rows)

    # Adiciona umas duplicatas propositais para validar drop_duplicates()
    df = pd.concat([df, df.iloc[:5]], ignore_index=True)

    out_path = "data/sales.csv"
    df.to_csv(out_path, index=False)
    print(f"[OK] Gerado {out_path} com {len(df)} linhas.")


if __name__ == "__main__":
    main()