"""
Blueprint de Relatórios (Consultas C1 a C8 do script 05) e exportação CSV.
Conforme Seções 6 e 10.6 do SDD.
"""

import csv
import io
from flask import Blueprint, Response, abort, flash, g, render_template
import psycopg
from auth import login_obrigatorio
from db import consultar
from erros import traduzir_erro

relatorios_bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")

CONSULTAS = {
    "c1": {
        "codigo": "C1",
        "titulo": "Faturamento por Tipo de Cliente e Forma de Pagamento",
        "descricao": "Resume pedidos com pagamento aprovado e não cancelados, agrupados por perfil (PF/PJ) e forma de pagamento (mínimo de 2 pedidos).",
        "sql": """
            SELECT tipo_cliente, forma_pagamento, COUNT(*) AS qtd_pedidos,
                   SUM(valor_total) AS faturamento,
                   ROUND(AVG(valor_total), 2) AS ticket_medio
            FROM vw_painel_pedidos
            WHERE status_pagamento = 'APROVADO'
              AND status_logistico <> 'CANCELADO'
            GROUP BY tipo_cliente, forma_pagamento
            HAVING COUNT(*) >= 2
            ORDER BY faturamento DESC
        """,
    },
    "c2": {
        "codigo": "C2",
        "titulo": "Clientes sem Pagamentos Aprovados",
        "descricao": "Lista clientes cadastrados que ainda não possuem nenhuma transação aprovada.",
        "sql": """
            SELECT c.cod_cliente,
                   COALESCE(pf.nome, pj.razao_social) AS nome,
                   c.email
            FROM clientes c
            LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
            LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
            WHERE NOT EXISTS (
                SELECT 1 FROM pedidos p
                JOIN transacoes_financeiras t ON t.cod_pedido = p.cod_pedido
                WHERE p.cod_cliente = c.cod_cliente
                  AND t.situacao_pagamento = 'APROVADO'
            )
        """,
    },
    "c3": {
        "codigo": "C3",
        "titulo": "Produtos com Preço Acima de Todos os Custos",
        "descricao": "Produtos com fornecedor vinculado cujo preço de venda vigente supera o custo de todos os seus fornecedores.",
        "sql": """
            SELECT pr.cod_produto, pr.nome, hp.valor_venda
            FROM produtos pr
            JOIN historico_precos hp ON hp.cod_produto = pr.cod_produto
            WHERE hp.data_vigencia = (
                SELECT MAX(h2.data_vigencia)
                FROM historico_precos h2
                WHERE h2.cod_produto = pr.cod_produto
                  AND h2.data_vigencia <= CURRENT_DATE)
              AND EXISTS (SELECT 1 FROM fornece f WHERE f.cod_produto = pr.cod_produto)
              AND hp.valor_venda > ALL (
                  SELECT f.preco_custo FROM fornece f
                  WHERE f.cod_produto = pr.cod_produto)
        """,
    },
    "c4": {
        "codigo": "C4",
        "titulo": "Comparação de Custos entre Fornecedores",
        "descricao": "Fornecedores que cobram acima de pelo menos um concorrente para o mesmo produto.",
        "sql": """
            SELECT fo.razao_social AS fornecedor, pr.nome AS produto, f.preco_custo
            FROM fornece f
            JOIN fornecedores fo ON fo.cod_fornecedor = f.cod_fornecedor
            JOIN produtos pr ON pr.cod_produto = f.cod_produto
            WHERE f.preco_custo > SOME (
                SELECT f2.preco_custo FROM fornece f2
                WHERE f2.cod_produto = f.cod_produto
                  AND f2.cod_fornecedor <> f.cod_fornecedor)
            ORDER BY pr.nome, f.preco_custo DESC
        """,
    },
    "c5": {
        "codigo": "C5",
        "titulo": "Produtos Adquiridos por Pessoas Jurídicas",
        "descricao": "Catálogo de produtos que já constaram em pedidos realizados por clientes PJ.",
        "sql": """
            SELECT pr.cod_produto, pr.nome, pr.categoria
            FROM produtos pr
            WHERE pr.cod_produto IN (
                SELECT ct.cod_produto
                FROM contem ct
                JOIN pedidos p ON p.cod_pedido = ct.cod_pedido
                JOIN pessoas_juridicas pj ON pj.cod_cliente = p.cod_cliente)
        """,
    },
    "c6": {
        "codigo": "C6",
        "titulo": "Receita e Margem de Lucro por Categoria",
        "descricao": "Consolida unidades vendidas, receita, lucro e margem percentual por categoria em pedidos não cancelados.",
        "sql": """
            SELECT li.categoria,
                   SUM(li.qtd_adquirida) AS unidades,
                   SUM(li.receita_item) AS receita,
                   SUM(li.lucro_item) AS lucro,
                   ROUND(100 * SUM(li.lucro_item) / SUM(li.receita_item), 1) AS margem_pct
            FROM vw_lucro_itens li
            JOIN pedidos p ON p.cod_pedido = li.cod_pedido
            WHERE p.status_logistico <> 'CANCELADO'
            GROUP BY li.categoria
            HAVING SUM(li.lucro_item) > 0
            ORDER BY lucro DESC
        """,
    },
    "c7": {
        "codigo": "C7",
        "titulo": "Pedidos com Margem Abaixo da Média Global",
        "descricao": "Identifica pedidos ativos cuja margem percentual ficou inferior à margem média geral da operação.",
        "sql": """
            SELECT lp.cod_pedido, p.cod_cliente, lp.receita, lp.lucro, lp.margem_pct
            FROM vw_lucro_pedidos lp
            JOIN pedidos p ON p.cod_pedido = lp.cod_pedido
            WHERE p.status_logistico <> 'CANCELADO'
              AND lp.margem_pct < (
                  SELECT ROUND(100 * SUM(lp2.lucro) / SUM(lp2.receita), 1)
                  FROM vw_lucro_pedidos lp2
                  JOIN pedidos p2 ON p2.cod_pedido = lp2.cod_pedido
                  WHERE p2.status_logistico <> 'CANCELADO')
            ORDER BY lp.margem_pct
        """,
    },
    "c8": {
        "codigo": "C8",
        "titulo": "Produtos com Estoque Baixo (< 10 unidades)",
        "descricao": "Produtos cuja soma do estoque mais recente em todos os depósitos é inferior a 10 unidades.",
        "sql": """
            SELECT pr.cod_produto, pr.nome,
                   COALESCE(SUM(a.qtd_estoque), 0) AS estoque_total
            FROM produtos pr
            LEFT JOIN armazena a
                   ON a.cod_produto = pr.cod_produto
                  AND a.data_hora_registro = (
                      SELECT MAX(a2.data_hora_registro)
                      FROM armazena a2
                      WHERE a2.cod_produto = a.cod_produto
                        AND a2.cod_deposito = a.cod_deposito)
            GROUP BY pr.cod_produto, pr.nome
            HAVING COALESCE(SUM(a.qtd_estoque), 0) < 10
            ORDER BY estoque_total
        """,
    },
}


@relatorios_bp.route("/")
@login_obrigatorio
def index():
    return render_template("relatorios/index.html", consultas=CONSULTAS)


@relatorios_bp.route("/<codigo>")
@login_obrigatorio
def ver(codigo: str):
    item = CONSULTAS.get(codigo.lower())
    if not item:
        abort(404)

    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        linhas = consultar(u, s, item["sql"])
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        linhas = []

    colunas = list(linhas[0].keys()) if linhas else []
    return render_template(
        "relatorios/ver.html",
        codigo=codigo.lower(),
        item=item,
        colunas=colunas,
        linhas=linhas,
    )


@relatorios_bp.route("/<codigo>/csv")
@login_obrigatorio
def exportar_csv(codigo: str):
    item = CONSULTAS.get(codigo.lower())
    if not item:
        abort(404)

    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        linhas = consultar(u, s, item["sql"])
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        abort(500)

    saida = io.StringIO()
    if linhas:
        escritor = csv.DictWriter(saida, fieldnames=list(linhas[0].keys()), delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)

    conteudo = "\ufeff" + saida.getvalue()  # BOM UTF-8 para abrir acentos direto no Excel
    return Response(
        conteudo,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=relatorio_{codigo.lower()}.csv"
        },
    )
