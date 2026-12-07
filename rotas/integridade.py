"""
Blueprint da Tela de Integridade - Verificações 2a a 2g do script 04.
Conforme Seções 1.3 e 10.6 do SDD.
"""

from flask import Blueprint, flash, g, render_template
import psycopg
from auth import login_obrigatorio
from db import consultar
from erros import traduzir_erro

integridade_bp = Blueprint("integridade", __name__, url_prefix="/integridade")

VERIFICACOES = [
    {
        "codigo": "2a",
        "titulo": "Total do pedido igual à soma dos itens",
        "descricao": "Localiza pedidos cujo valor_total difere da soma de (qtd_adquirida * pr_unitario) em contem.",
        "sql": """
            SELECT p.cod_pedido, p.valor_total
            FROM pedidos p
            WHERE p.valor_total <> (
                SELECT COALESCE(SUM(qtd_adquirida * pr_unitario), 0)
                FROM contem c WHERE c.cod_pedido = p.cod_pedido
            )
        """,
    },
    {
        "codigo": "2b",
        "titulo": "Exclusividade e totalidade PF / PJ",
        "descricao": "Confere que cada cliente pertence a exatamente um subtipo (pessoas_fisicas ou pessoas_juridicas).",
        "sql": """
            SELECT c.cod_cliente, c.email
            FROM clientes c
            WHERE (SELECT COUNT(*) FROM pessoas_fisicas  f WHERE f.cod_cliente = c.cod_cliente)
                + (SELECT COUNT(*) FROM pessoas_juridicas j WHERE j.cod_cliente = c.cod_cliente) <> 1
        """,
    },
    {
        "codigo": "2c",
        "titulo": "Custo de fornecedor menor que o preço de venda vigente",
        "descricao": "Localiza vínculos em fornece com preco_custo igual ou superior ao preço de venda atual.",
        "sql": """
            SELECT f.cod_fornecedor, f.cod_produto, f.preco_custo
            FROM fornece f
            WHERE f.preco_custo >= (
                SELECT valor_venda FROM historico_precos h
                WHERE h.cod_produto = f.cod_produto
                  AND h.data_vigencia <= CURRENT_DATE
                ORDER BY data_vigencia DESC LIMIT 1
            )
        """,
    },
    {
        "codigo": "2d",
        "titulo": "Ausência de pedidos vazios",
        "descricao": "Localiza pedidos sem nenhum item registrado em contem.",
        "sql": """
            SELECT p.cod_pedido, p.status_logistico
            FROM pedidos p
            WHERE NOT EXISTS (SELECT 1 FROM contem c WHERE c.cod_pedido = p.cod_pedido)
        """,
    },
    {
        "codigo": "2e",
        "titulo": "Produtos com preço de venda vigente",
        "descricao": "Localiza produtos sem nenhum preço válido na data atual em historico_precos.",
        "sql": """
            SELECT pr.cod_produto, pr.nome
            FROM produtos pr
            WHERE NOT EXISTS (
                SELECT 1 FROM historico_precos h
                WHERE h.cod_produto = pr.cod_produto
                  AND h.data_vigencia <= CURRENT_DATE
            )
        """,
    },
    {
        "codigo": "2f",
        "titulo": "Produtos com fornecedor vinculado",
        "descricao": "Localiza produtos sem fornecedor (ficariam de fora das views de lucro).",
        "sql": """
            SELECT pr.cod_produto, pr.nome
            FROM produtos pr
            WHERE NOT EXISTS (SELECT 1 FROM fornece f WHERE f.cod_produto = pr.cod_produto)
        """,
    },
    {
        "codigo": "2g",
        "titulo": "Pagamentos aprovados coerentes com o total do pedido",
        "descricao": "Localiza transações aprovadas cujo valor difere do valor_total do pedido.",
        "sql": """
            SELECT p.cod_pedido, t.num_transacao, t.valor AS valor_pago, p.valor_total
            FROM pedidos p
            JOIN transacoes_financeiras t ON t.cod_pedido = p.cod_pedido
            WHERE t.situacao_pagamento = 'APROVADO'
              AND t.valor <> p.valor_total
        """,
    },
]


@integridade_bp.route("/")
@login_obrigatorio
def index():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    resultados = []
    tudo_ok = True

    try:
        for v in VERIFICACOES:
            linhas = consultar(u, s, v["sql"])
            ok = len(linhas) == 0
            if not ok:
                tudo_ok = False
            colunas = list(linhas[0].keys()) if linhas else []
            resultados.append({
                "codigo": v["codigo"],
                "titulo": v["titulo"],
                "descricao": v["descricao"],
                "ok": ok,
                "colunas": colunas,
                "linhas": linhas,
            })
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        tudo_ok = False

    return render_template("integridade/index.html", resultados=resultados, tudo_ok=tudo_ok)
