# DataPilot — Painel de Vendas & Agente Analítico

Painel interativo em [Streamlit](https://streamlit.io/) e agente de análise de vendas com *function calling* via [OpenRouter](https://openrouter.ai/) (com *fallback* local quando não há chave configurada), filtros por categoria e gráficos em [Plotly](https://plotly.com/python/).

## Funcionalidades

- **KPIs e gráficos interativos:** receita total, número de pedidos, ticket médio, mini-gráfico de área e série temporal de receita mensal (`monthy_revenue`), com filtro múltiplo por categoria na barra lateral.
- **Métricas de negócio isoladas (`src/metrics.py`):** cálculo de pedidos concluídos (`completed_orders`), receita total (`total_revenue`), total de pedidos (`total_orders`), unidades vendidas (`product_sold`), clientes únicos (`unique_clients`), ticket médio (`average_ticket_value`), taxa de cancelamento (`cancellation_fee`) e receita mensal (`monthy_revenue`).
- **Agente com ferramentas (`src/llm.py`):** integra com a API compatível com OpenAI do OpenRouter (`openrouter/free` por padrão) expondo `sales_summary`, `monthly_revenue` e `revenue_by_category`, com modo local de contingência caso `OPENROUTER_API_KEY` não esteja definida.
- **Feedback na interface (`src/app.py`):** indicador de carregamento (`st.spinner`), persistência do último resultado em `st.session_state` e exibição deduplicada das ferramentas utilizadas.

## Estrutura do projeto

```text
analise_de_dados_com_agentes/
├── data/                  # Dados brutos
├── data_processed/        # Dados tratados (ex.: sales_clean.csv)
├── src/
│   ├── app.py             # Interface Streamlit, filtros e gráficos
│   ├── llm.py             # Integração OpenRouter, tools e fallback local
│   ├── metrics.py         # Funções de métricas com pandas e Decimal
│   └── preprocess.py      # Pré-processamento dos dados
├── generate_data.py       # Geração de dados de exemplo
├── main.py                # Ponto de entrada do Streamlit
├── .env.example           # Exemplo de variáveis de ambiente
├── .gitignore
└── requirements.txt
