from datetime import date
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
import psycopg
from auth import gerente_obrigatorio, login_obrigatorio
from db import chamar_procedure, consultar, executar
from erros import traduzir_erro

clientes_bp = Blueprint("clientes", __name__, url_prefix="/clientes")


@clientes_bp.route("/")
@login_obrigatorio
def listar():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    busca = request.args.get("q", "").strip()

    sql = """
        SELECT c.cod_cliente,
               COALESCE(pf.nome, pj.razao_social) AS nome,
               CASE WHEN pf.cod_cliente IS NOT NULL THEN 'PF' ELSE 'PJ' END AS tipo,
               COALESCE(pf.cpf, pj.cnpj) AS documento,
               c.email, c.cidade,
               COALESCE(STRING_AGG(t.telefone, ', ' ORDER BY t.telefone), '—') AS telefones
        FROM clientes c
        LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
        LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
        LEFT JOIN telefones_cliente t ON t.cod_cliente = c.cod_cliente
        WHERE (%s = '' OR COALESCE(pf.nome, pj.razao_social) ILIKE %s OR c.email ILIKE %s)
        GROUP BY c.cod_cliente, pf.cod_cliente, pf.nome, pf.cpf,
                 pj.cod_cliente, pj.razao_social, pj.cnpj, c.email, c.cidade
        ORDER BY nome
    """
    like = f"%{busca}%"
    try:
        clientes = consultar(u, s, sql, (busca, like, like))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        clientes = []

    return render_template("clientes/lista.html", clientes=clientes, busca=busca)


@clientes_bp.route("/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo():
    if request.method == "POST":
        u, s = g.sessao["usuario"], g.sessao["senha"]
        tipo = request.form.get("tipo", "PF").strip().upper()
        nome_ou_razao = request.form.get("nome_ou_razao", "").strip()
        documento = request.form.get("documento", "").strip()
        email = request.form.get("email", "").strip()
        telefone = request.form.get("telefone", "").strip() or None
        rua = request.form.get("rua", "").strip()
        numero = request.form.get("numero", "").strip()
        bairro = request.form.get("bairro", "").strip()
        cidade = request.form.get("cidade", "").strip()
        cep = request.form.get("cep", "").strip()

        if tipo == "PF" and (len(documento) != 11 or not documento.isdigit()):
            flash("CPF deve conter exatamente 11 dígitos numéricos.", "danger")
            return render_template("clientes/form.html", dados=request.form)
        if tipo == "PJ" and (len(documento) != 14 or not documento.isdigit()):
            flash("CNPJ deve conter exatamente 14 dígitos numéricos.", "danger")
            return render_template("clientes/form.html", dados=request.form)
        if len(cep) != 8 or not cep.isdigit():
            flash("CEP deve conter exatamente 8 dígitos numéricos.", "danger")
            return render_template("clientes/form.html", dados=request.form)

        proc = "cadastrar_cliente_pf" if tipo == "PF" else "cadastrar_cliente_pj"
        args = (email, rua, numero, bairro, cidade, cep, nome_ou_razao, documento, telefone, None)

        try:
            retorno = chamar_procedure(u, s, proc, args)
            cod_novo = retorno["p_cod_cliente"] if retorno else None
            flash("Cliente cadastrado com sucesso!", "success")
            if cod_novo:
                return redirect(url_for("clientes.detalhe", cod_cliente=cod_novo))
            return redirect(url_for("clientes.listar"))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")
            return render_template("clientes/form.html", dados=request.form)

    return render_template("clientes/form.html", dados={})


@clientes_bp.route("/<int:cod_cliente>")
@login_obrigatorio
def detalhe(cod_cliente: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        cliente = consultar(
            u, s,
            """
            SELECT c.*,
                   COALESCE(pf.nome, pj.razao_social) AS nome,
                   CASE WHEN pf.cod_cliente IS NOT NULL THEN 'PF' ELSE 'PJ' END AS tipo,
                   COALESCE(pf.cpf, pj.cnpj) AS documento
            FROM clientes c
            LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
            LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
            WHERE c.cod_cliente = %s
            """,
            (cod_cliente,),
            um=True,
        )
        if not cliente:
            abort(404)

        telefones = consultar(
            u, s,
            "SELECT telefone FROM telefones_cliente WHERE cod_cliente = %s ORDER BY telefone",
            (cod_cliente,),
        )
        pedidos = consultar(
            u, s,
            "SELECT * FROM vw_painel_pedidos WHERE cod_cliente = %s ORDER BY data_solicitacao DESC",
            (cod_cliente,),
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        abort(500)

    return render_template(
        "clientes/detalhe.html",
        cliente=cliente,
        telefones=telefones,
        pedidos=pedidos,
    )


@clientes_bp.route("/<int:cod_cliente>/telefones", methods=["POST"])
@gerente_obrigatorio
def adicionar_telefone(cod_cliente: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    telefone = request.form.get("telefone", "").strip()
    if not telefone:
        flash("Informe um número de telefone.", "warning")
        return redirect(url_for("clientes.detalhe", cod_cliente=cod_cliente))

    try:
        executar(
            u, s,
            "INSERT INTO telefones_cliente (cod_cliente, telefone) VALUES (%s, %s)",
            (cod_cliente, telefone),
        )
        flash("Telefone adicionado com sucesso!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("clientes.detalhe", cod_cliente=cod_cliente))


@clientes_bp.route("/<int:cod_cliente>/telefones/remover", methods=["POST"])
@gerente_obrigatorio
def remover_telefone(cod_cliente: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    telefone = request.form.get("telefone", "").strip()
    try:
        executar(
            u, s,
            "DELETE FROM telefones_cliente WHERE cod_cliente = %s AND telefone = %s",
            (cod_cliente, telefone),
        )
        flash("Telefone removido com sucesso.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("clientes.detalhe", cod_cliente=cod_cliente))


@clientes_bp.route("/<int:cod_cliente>/remover", methods=["POST"])
@gerente_obrigatorio
def remover(cod_cliente: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        qtd = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM pedidos WHERE cod_cliente = %s",
            (cod_cliente,),
            um=True,
        )
        total_pedidos = qtd["total"] if qtd else 0
        if total_pedidos > 0:
            flash(
                f"Não é possível remover este cliente: ele possui {total_pedidos} pedido(s) registrado(s).",
                "danger",
            )
            return redirect(url_for("clientes.detalhe", cod_cliente=cod_cliente))

        # ON DELETE CASCADE remove automaticamente PF/PJ e telefones_cliente
        executar(u, s, "DELETE FROM clientes WHERE cod_cliente = %s", (cod_cliente,))
        flash("Cliente removido com sucesso.", "success")
        return redirect(url_for("clientes.listar"))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        return redirect(url_for("clientes.detalhe", cod_cliente=cod_cliente))
