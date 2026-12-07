from flask import Blueprint, flash, g, redirect, render_template, request, url_for
import psycopg
from auth import gerente_obrigatorio, login_obrigatorio
from db import consultar, executar
from erros import traduzir_erro

depositos_bp = Blueprint("depositos", __name__)


@depositos_bp.route("/depositos")
@login_obrigatorio
def listar_depositos():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        depositos = consultar(
            u, s,
            """
            SELECT d.*, COALESCE(SUM(e.qtd_estoque), 0) AS total_itens
            FROM depositos d
            LEFT JOIN vw_estoque_atual e ON e.cod_deposito = d.cod_deposito
            GROUP BY d.cod_deposito
            ORDER BY d.nome
            """,
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        depositos = []

    return render_template("depositos/lista.html", depositos=depositos)


@depositos_bp.route("/depositos/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo_deposito():
    if request.method == "POST":
        u, s = g.sessao["usuario"], g.sessao["senha"]
        nome = request.form.get("nome", "").strip()
        rua = request.form.get("rua", "").strip()
        numero = request.form.get("numero", "").strip()
        bairro = request.form.get("bairro", "").strip()
        cidade = request.form.get("cidade", "").strip()
        cep = request.form.get("cep", "").strip()

        if len(cep) != 8 or not cep.isdigit():
            flash("CEP deve conter exatamente 8 dígitos numéricos.", "danger")
            return render_template("depositos/form.html", dados=request.form)

        try:
            executar(
                u, s,
                """
                INSERT INTO depositos (nome, rua, numero, bairro, cidade, cep)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (nome, rua, numero, bairro, cidade, cep),
            )
            flash("Depósito cadastrado com sucesso!", "success")
            return redirect(url_for("depositos.listar_depositos"))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")
            return render_template("depositos/form.html", dados=request.form)

    return render_template("depositos/form.html", dados={})


@depositos_bp.route("/estoque")
@login_obrigatorio
def listar_estoque():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    cod_deposito = request.args.get("deposito", "").strip()

    try:
        depositos = consultar(u, s, "SELECT cod_deposito, nome FROM depositos ORDER BY nome")
        estoque = consultar(
            u, s,
            """
            SELECT * FROM vw_estoque_atual
            WHERE (%s = '' OR cod_deposito = NULLIF(%s, '')::INTEGER)
            ORDER BY produto, deposito
            """,
            (cod_deposito, cod_deposito),
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        depositos, estoque = [], []

    return render_template(
        "depositos/estoque.html",
        estoque=estoque,
        depositos=depositos,
        deposito_selecionado=cod_deposito,
    )


@depositos_bp.route("/estoque/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo_estoque():
    u, s = g.sessao["usuario"], g.sessao["senha"]

    if request.method == "POST":
        cod_produto = request.form.get("cod_produto", type=int)
        cod_deposito = request.form.get("cod_deposito", type=int)
        qtd_estoque = request.form.get("qtd_estoque", type=int)

        if not cod_produto or not cod_deposito or qtd_estoque is None or qtd_estoque < 0:
            flash("Selecione produto, depósito e informe uma quantidade válida (>= 0).", "danger")
            return redirect(url_for("depositos.novo_estoque"))

        try:
            executar(
                u, s,
                """
                INSERT INTO armazena (cod_produto, cod_deposito, qtd_estoque)
                VALUES (%s, %s, %s)
                """,
                (cod_produto, cod_deposito, qtd_estoque),
            )
            flash("Registro de estoque atualizado (histórico preservado)!", "success")
            return redirect(url_for("depositos.listar_estoque"))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")

    try:
        produtos = consultar(u, s, "SELECT cod_produto, nome FROM produtos ORDER BY nome")
        depositos = consultar(u, s, "SELECT cod_deposito, nome FROM depositos ORDER BY nome")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        produtos, depositos = [], []

    return render_template("depositos/form_estoque.html", produtos=produtos, depositos=depositos)


@depositos_bp.route("/depositos/<int:cod_deposito>/remover", methods=["POST"])
@gerente_obrigatorio
def remover_deposito(cod_deposito: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        refs = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM armazena WHERE cod_deposito = %s",
            (cod_deposito,),
            um=True,
        )
        total = refs["total"] if refs else 0
        if total > 0:
            flash(
                f"Não é possível remover este depósito: há {total} registro(s) de estoque vinculados a ele.",
                "danger",
            )
            return redirect(url_for("depositos.listar_depositos"))

        executar(u, s, "DELETE FROM depositos WHERE cod_deposito = %s", (cod_deposito,))
        flash("Depósito removido com sucesso.", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("depositos.listar_depositos"))
