from flask import Blueprint, flash, g, render_template
import psycopg
from auth import login_obrigatorio
from db import consultar
from erros import traduzir_erro

painel_bp = Blueprint("painel", __name__)


@painel_bp.route("/")
@login_obrigatorio
def index():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        resumo = consultar(
            u, s,
            """
            SELECT
                (SELECT COUNT(*) FROM clientes) AS total_clientes,
                (SELECT COUNT(*) FROM produtos) AS total_produtos,
                (SELECT COUNT(*) FROM pedidos) AS total_pedidos,
                (SELECT COALESCE(SUM(valor_total), 0)
                   FROM vw_painel_pedidos
                  WHERE status_pagamento = 'APROVADO'
                    AND status_logistico <> 'CANCELADO') AS faturamento_aprovado
            """,
            um=True,
        )
        por_status = consultar(
            u, s,
            """
            SELECT status_logistico, COUNT(*) AS qtd
            FROM pedidos
            GROUP BY status_logistico
            ORDER BY status_logistico
            """,
        )
        # Consulta C1 para o gráfico de faturamento
        dados_c1 = consultar(
            u, s,
            """
            SELECT tipo_cliente, forma_pagamento,
                   SUM(valor_total)::FLOAT AS faturamento
            FROM vw_painel_pedidos
            WHERE status_pagamento = 'APROVADO'
              AND status_logistico <> 'CANCELADO'
            GROUP BY tipo_cliente, forma_pagamento
            HAVING COUNT(*) >= 2
            ORDER BY faturamento DESC
            """,
        )
        # Consulta C6 para o gráfico de lucro e margem por categoria
        dados_c6 = consultar(
            u, s,
            """
            SELECT li.categoria,
                   SUM(li.lucro_item)::FLOAT AS lucro,
                   ROUND(100 * SUM(li.lucro_item) / SUM(li.receita_item), 1)::FLOAT AS margem_pct
            FROM vw_lucro_itens li
            JOIN pedidos p ON p.cod_pedido = li.cod_pedido
            WHERE p.status_logistico <> 'CANCELADO'
            GROUP BY li.categoria
            HAVING SUM(li.lucro_item) > 0
            ORDER BY lucro DESC
            """,
        )
        # Consulta C8 para o alerta de estoque baixo
        estoque_baixo = consultar(
            u, s,
            """
            SELECT pr.cod_produto, pr.nome,
                   COALESCE(SUM(a.qtd_estoque), 0) AS estoque_total
            FROM produtos pr
            LEFT JOIN vw_estoque_atual a ON a.cod_produto = pr.cod_produto
            GROUP BY pr.cod_produto, pr.nome
            HAVING COALESCE(SUM(a.qtd_estoque), 0) < 10
            ORDER BY estoque_total
            """,
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        resumo, por_status, dados_c1, dados_c6, estoque_baixo = {}, [], [], [], []

    grafico_c1 = {
        "labels": [f"{r['tipo_cliente']} - {r['forma_pagamento']}" for r in dados_c1],
        "valores": [r["faturamento"] for r in dados_c1],
    }
    grafico_c6 = {
        "labels": [r["categoria"] for r in dados_c6],
        "lucros": [r["lucro"] for r in dados_c6],
        "margens": [r["margem_pct"] for r in dados_c6],
    }

    return render_template(
        "painel.html",
        resumo=resumo,
        por_status=por_status,
        estoque_baixo=estoque_baixo,
        grafico_c1=grafico_c1,
        grafico_c6=grafico_c6,
    )
