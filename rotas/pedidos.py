"""
Blueprint de Pedidos: listagem, criação, itens, pagamento, transição de status e cancelamento.
Conforme Seções 9 e 10.5 do SDD.
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
import psycopg
from auth import gerente_obrigatorio, login_obrigatorio
from db import chamar_procedure, consultar, executar
from erros import traduzir_erro

pedidos_bp = Blueprint("pedidos", __name__, url_prefix="/pedidos")

TRANSICOES_VALIDAS = {
    "PENDENTE": ["SEPARACAO"],
    "SEPARACAO": ["ENVIADO"],
    "ENVIADO": ["ENTREGUE"],
    "ENTREGUE": [],
    "CANCELADO": [],
}

FORMAS_PAGAMENTO = [
    ("PIX", "PIX"),
    ("BOLETO", "Boleto Bancário"),
    ("CARTAO_CREDITO", "Cartão de Crédito"),
    ("CARTAO_DEBITO", "Cartão de Débito"),
    ("TRANSFERENCIA", "Transferência Bancária"),
]


@pedidos_bp.route("/")
@login_obrigatorio
def listar():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    status = request.args.get("status", "").strip()
    tipo = request.args.get("tipo", "").strip()

    sql = """
        SELECT vp.*, COALESCE(pf.nome, pj.razao_social) AS nome_cliente
        FROM vw_painel_pedidos vp
        LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = vp.cod_cliente
        LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = vp.cod_cliente
        WHERE (%s = '' OR vp.status_logistico = %s)
          AND (%s = '' OR vp.tipo_cliente = %s)
        ORDER BY vp.data_solicitacao DESC, vp.cod_pedido DESC
    """
    try:
        pedidos = consultar(u, s, sql, (status, status, tipo, tipo))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        pedidos = []

    return render_template(
        "pedidos/lista.html",
        pedidos=pedidos,
        status_filtro=status,
        tipo_filtro=tipo,
    )


@pedidos_bp.route("/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo():
    u, s = g.sessao["usuario"], g.sessao["senha"]

    if request.method == "POST":
        cod_cliente = request.form.get("cod_cliente", type=int)
        cod_produto = request.form.get("cod_produto", type=int)
        quantidade = request.form.get("quantidade", type=int)

        if not cod_cliente or not cod_produto or not quantidade or quantidade <= 0:
            flash("Selecione cliente, produto e informe quantidade maior que zero.", "danger")
            return redirect(url_for("pedidos.novo"))

        try:
            retorno = chamar_procedure(
                u, s,
                "criar_pedido",
                (cod_cliente, cod_produto, quantidade, None),
            )
            cod_novo = retorno["p_cod_pedido"] if retorno else None
            flash("Pedido criado com sucesso!", "success")
            if cod_novo:
                return redirect(url_for("pedidos.detalhe", cod_pedido=cod_novo))
            return redirect(url_for("pedidos.listar"))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")

    try:
        clientes = consultar(
            u, s,
            """
            SELECT c.cod_cliente,
                   COALESCE(pf.nome, pj.razao_social) AS nome,
                   CASE WHEN pf.cod_cliente IS NOT NULL THEN 'PF' ELSE 'PJ' END AS tipo
            FROM clientes c
            LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
            LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
            ORDER BY nome
            """,
        )
        produtos = consultar(
            u, s,
            """
            SELECT pr.cod_produto, pr.nome, vp.valor_venda
            FROM produtos pr
            JOIN vw_preco_vigente vp ON vp.cod_produto = pr.cod_produto
            ORDER BY pr.nome
            """,
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        clientes, produtos = [], []

    return render_template("pedidos/form.html", clientes=clientes, produtos=produtos)


@pedidos_bp.route("/<int:cod_pedido>")
@login_obrigatorio
def detalhe(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        pedido = consultar(
            u, s,
            """
            SELECT vp.*, COALESCE(pf.nome, pj.razao_social) AS nome_cliente, c.email
            FROM vw_painel_pedidos vp
            JOIN clientes c ON c.cod_cliente = vp.cod_cliente
            LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
            LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
            WHERE vp.cod_pedido = %s
            """,
            (cod_pedido,),
            um=True,
        )
        if not pedido:
            abort(404)

        itens = consultar(
            u, s,
            """
            SELECT ct.cod_produto, pr.nome AS produto, pr.categoria,
                   ct.qtd_adquirida, ct.pr_unitario,
                   (ct.qtd_adquirida * ct.pr_unitario) AS subtotal,
                   li.custo_unitario, li.lucro_item
            FROM contem ct
            JOIN produtos pr ON pr.cod_produto = ct.cod_produto
            LEFT JOIN vw_lucro_itens li
                   ON li.cod_pedido = ct.cod_pedido AND li.cod_produto = ct.cod_produto
            WHERE ct.cod_pedido = %s
            ORDER BY pr.nome
            """,
            (cod_pedido,),
        )
        lucro = consultar(
            u, s,
            "SELECT * FROM vw_lucro_pedidos WHERE cod_pedido = %s",
            (cod_pedido,),
            um=True,
        )
        transacoes = consultar(
            u, s,
            """
            SELECT * FROM transacoes_financeiras
            WHERE cod_pedido = %s
            ORDER BY data_transacao DESC, num_transacao DESC
            """,
            (cod_pedido,),
        )
        produtos_disponiveis = consultar(
            u, s,
            """
            SELECT pr.cod_produto, pr.nome, vp.valor_venda
            FROM produtos pr
            JOIN vw_preco_vigente vp ON vp.cod_produto = pr.cod_produto
            ORDER BY pr.nome
            """,
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        abort(500)

    # Regras da Seção 9 para exibir apenas ações permitidas na tela
    pode_adicionar_item = (
        pedido["status_logistico"] == "PENDENTE" and len(transacoes) == 0
    )
    tem_pagamento_ativo = any(
        t["situacao_pagamento"] in ("PENDENTE", "APROVADO") for t in transacoes
    )
    pode_pagar = (
        pedido["status_logistico"] != "CANCELADO"
        and len(itens) > 0
        and not tem_pagamento_ativo
    )
    proximos_status = TRANSICOES_VALIDAS.get(pedido["status_logistico"], [])
    pode_cancelar = pedido["status_logistico"] in ("PENDENTE", "SEPARACAO")

    return render_template(
        "pedidos/detalhe.html",
        pedido=pedido,
        itens=itens,
        lucro=lucro,
        transacoes=transacoes,
        produtos_disponiveis=produtos_disponiveis,
        formas_pagamento=FORMAS_PAGAMENTO,
        pode_adicionar_item=pode_adicionar_item,
        pode_pagar=pode_pagar,
        proximos_status=proximos_status,
        pode_cancelar=pode_cancelar,
    )


@pedidos_bp.route("/<int:cod_pedido>/itens", methods=["POST"])
@gerente_obrigatorio
def adicionar_item(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    cod_produto = request.form.get("cod_produto", type=int)
    quantidade = request.form.get("quantidade", type=int)

    if not cod_produto or not quantidade or quantidade <= 0:
        flash("Selecione um produto e informe quantidade maior que zero.", "danger")
        return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))

    try:
        chamar_procedure(u, s, "adicionar_item_pedido", (cod_pedido, cod_produto, quantidade))
        flash("Item adicionado e total recalculado!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/pagamento", methods=["POST"])
@gerente_obrigatorio
def registrar_pagamento(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    forma = request.form.get("forma_pagamento", "").strip()

    try:
        chamar_procedure(u, s, "registrar_pagamento", (cod_pedido, forma))
        flash("Pagamento registrado como PENDENTE!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/status", methods=["POST"])
@gerente_obrigatorio
def avancar_status(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    novo_status = request.form.get("novo_status", "").strip()

    try:
        executar(
            u, s,
            "UPDATE pedidos SET status_logistico = %s WHERE cod_pedido = %s",
            (novo_status, cod_pedido),
        )
        flash(f"Status atualizado para {novo_status}!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/cancelar", methods=["POST"])
@gerente_obrigatorio
def cancelar(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        chamar_procedure(u, s, "cancelar_pedido", (cod_pedido,))
        flash("Pedido cancelado! Se havia pagamento aprovado, o estorno foi gerado.", "warning")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/itens/<int:cod_produto>/remover", methods=["POST"])
@gerente_obrigatorio
def remover_item(cod_pedido: int, cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        ped = consultar(
            u, s,
            "SELECT status_logistico FROM pedidos WHERE cod_pedido = %s",
            (cod_pedido,),
            um=True,
        )
        trans = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM transacoes_financeiras WHERE cod_pedido = %s",
            (cod_pedido,),
            um=True,
        )
        itens = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM contem WHERE cod_pedido = %s",
            (cod_pedido,),
            um=True,
        )
        if not ped or ped["status_logistico"] != "PENDENTE" or (trans and trans["total"] > 0):
            flash("Só é possível remover itens de pedido PENDENTE sem transações.", "danger")
            return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))

        if not itens or itens["total"] <= 1:
            flash("Não é possível remover o último item do pedido. Se desejar, cancele o pedido.", "danger")
            return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))

        executar(
            u, s,
            "DELETE FROM contem WHERE cod_pedido = %s AND cod_produto = %s",
            (cod_pedido, cod_produto),
        )
        flash("Item removido e valor total recalculado.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/transacoes/<int:num_transacao>/remover", methods=["POST"])
@gerente_obrigatorio
def remover_transacao(cod_pedido: int, num_transacao: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        tr = consultar(
            u, s,
            "SELECT situacao_pagamento FROM transacoes_financeiras WHERE cod_pedido = %s AND num_transacao = %s",
            (cod_pedido, num_transacao),
            um=True,
        )
        if not tr or tr["situacao_pagamento"] not in ("PENDENTE", "RECUSADO"):
            flash(
                "Apenas transações PENDENTES ou RECUSADAS podem ser removidas. Para pagamentos aprovados, cancele o pedido.",
                "danger",
            )
            return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))

        executar(
            u, s,
            "DELETE FROM transacoes_financeiras WHERE cod_pedido = %s AND num_transacao = %s",
            (cod_pedido, num_transacao),
        )
        flash("Transação removida com sucesso.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))


@pedidos_bp.route("/<int:cod_pedido>/remover", methods=["POST"])
@gerente_obrigatorio
def remover(cod_pedido: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        trans = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM transacoes_financeiras WHERE cod_pedido = %s",
            (cod_pedido,),
            um=True,
        )
        if trans and trans["total"] > 0:
            flash(
                "Não é possível excluir um pedido que já possui transações financeiras. Utilize a opção Cancelar Pedido.",
                "danger",
            )
            return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))

        # ON DELETE CASCADE remove automaticamente os itens em contem
        executar(u, s, "DELETE FROM pedidos WHERE cod_pedido = %s", (cod_pedido,))
        flash("Pedido excluído com sucesso.", "success")
        return redirect(url_for("pedidos.listar"))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        return redirect(url_for("pedidos.detalhe", cod_pedido=cod_pedido))
