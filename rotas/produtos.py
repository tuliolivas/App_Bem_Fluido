from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
import psycopg
from auth import gerente_obrigatorio, login_obrigatorio
from db import consultar, executar, get_conexao
from erros import traduzir_erro

produtos_bp = Blueprint("produtos", __name__, url_prefix="/produtos")


@produtos_bp.route("/")
@login_obrigatorio
def listar():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    sql = """
        SELECT pr.cod_produto, pr.nome, pr.fabricante, pr.categoria,
               vp.valor_venda, vp.data_vigencia,
               COALESCE(est.estoque_total, 0) AS estoque_total
        FROM produtos pr
        LEFT JOIN vw_preco_vigente vp ON vp.cod_produto = pr.cod_produto
        LEFT JOIN (
            SELECT cod_produto, SUM(qtd_estoque) AS estoque_total
            FROM vw_estoque_atual
            GROUP BY cod_produto
        ) est ON est.cod_produto = pr.cod_produto
        ORDER BY pr.nome
    """
    try:
        produtos = consultar(u, s, sql)
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        produtos = []

    return render_template("produtos/lista.html", produtos=produtos)


@produtos_bp.route("/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo():
    if request.method == "POST":
        u, s = g.sessao["usuario"], g.sessao["senha"]
        nome = request.form.get("nome", "").strip()
        categoria = request.form.get("categoria", "").strip()
        fabricante = request.form.get("fabricante", "").strip()
        desc_tecnica = request.form.get("desc_tecnica", "").strip() or None
        valor_str = request.form.get("valor_venda", "").replace(",", ".").strip()

        try:
            valor_venda = Decimal(valor_str)
            if valor_venda <= 0:
                raise InvalidOperation()
        except InvalidOperation:
            flash("Informe um preço inicial válido maior que zero.", "danger")
            return render_template("produtos/form.html", dados=request.form)

        try:
            # Transação única: produto + preço inicial (Seção 10.3 do SDD)
            with get_conexao(u, s) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO produtos (nome, desc_tecnica, fabricante, categoria)
                        VALUES (%s, %s, %s, %s)
                        RETURNING cod_produto
                        """,
                        (nome, desc_tecnica, fabricante, categoria),
                    )
                    row = cur.fetchone()
                    cod_novo = row["cod_produto"] if row else None

                    cur.execute(
                        """
                        INSERT INTO historico_precos (cod_produto, data_vigencia, valor_venda)
                        VALUES (%s, %s, %s)
                        """,
                        (cod_novo, date.today(), valor_venda),
                    )

            flash(
                "Produto cadastrado com sucesso! Lembre-se de vincular um fornecedor para que ele apareça nos relatórios de lucro.",
                "warning",
            )
            return redirect(url_for("produtos.detalhe", cod_produto=cod_novo))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")
            return render_template("produtos/form.html", dados=request.form)

    return render_template("produtos/form.html", dados={})


@produtos_bp.route("/<int:cod_produto>")
@login_obrigatorio
def detalhe(cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        produto = consultar(
            u, s,
            """
            SELECT pr.*, vp.valor_venda AS preco_atual, vp.data_vigencia
            FROM produtos pr
            LEFT JOIN vw_preco_vigente vp ON vp.cod_produto = pr.cod_produto
            WHERE pr.cod_produto = %s
            """,
            (cod_produto,),
            um=True,
        )
        if not produto:
            abort(404)

        precos = consultar(
            u, s,
            """
            SELECT data_vigencia, valor_venda
            FROM historico_precos
            WHERE cod_produto = %s
            ORDER BY data_vigencia DESC
            """,
            (cod_produto,),
        )
        fornecedores = consultar(
            u, s,
            """
            SELECT f.cod_fornecedor, fo.razao_social, fo.cnpj, f.preco_custo
            FROM fornece f
            JOIN fornecedores fo ON fo.cod_fornecedor = f.cod_fornecedor
            WHERE f.cod_produto = %s
            ORDER BY f.preco_custo
            """,
            (cod_produto,),
        )
        estoque = consultar(
            u, s,
            "SELECT * FROM vw_estoque_atual WHERE cod_produto = %s ORDER BY deposito",
            (cod_produto,),
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        abort(500)

    return render_template(
        "produtos/detalhe.html",
        produto=produto,
        precos=precos,
        fornecedores=fornecedores,
        estoque=estoque,
        hoje=date.today().isoformat(),
    )


@produtos_bp.route("/<int:cod_produto>/precos", methods=["POST"])
@gerente_obrigatorio
def adicionar_preco(cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    data_vigencia = request.form.get("data_vigencia", "").strip() or date.today().isoformat()
    valor_str = request.form.get("valor_venda", "").replace(",", ".").strip()

    try:
        valor_venda = Decimal(valor_str)
        if valor_venda <= 0:
            raise InvalidOperation()
    except InvalidOperation:
        flash("Informe um valor de venda válido maior que zero.", "danger")
        return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))

    try:
        # Regra 1 da Seção 9: custo deve ser menor que o preço de venda (verificação 2c)
        maior_custo = consultar(
            u, s,
            "SELECT MAX(preco_custo) AS max_custo FROM fornece WHERE cod_produto = %s",
            (cod_produto,),
            um=True,
        )
        if maior_custo and maior_custo["max_custo"] is not None:
            if valor_venda <= maior_custo["max_custo"]:
                flash(
                    f"Preço inválido: deve ser maior que o maior custo de fornecedor (R$ {maior_custo['max_custo']:.2f}).",
                    "danger",
                )
                return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))

        executar(
            u, s,
            """
            INSERT INTO historico_precos (cod_produto, data_vigencia, valor_venda)
            VALUES (%s, %s, %s)
            """,
            (cod_produto, data_vigencia, valor_venda),
        )
        flash("Novo preço registrado com sucesso!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))


@produtos_bp.route("/<int:cod_produto>/precos/remover", methods=["POST"])
@gerente_obrigatorio
def remover_preco(cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    data_vigencia = request.form.get("data_vigencia", "").strip()
    try:
        vigentes = consultar(
            u, s,
            """
            SELECT COUNT(*) AS total
            FROM historico_precos
            WHERE cod_produto = %s
              AND data_vigencia <= CURRENT_DATE
              AND data_vigencia <> %s::DATE
            """,
            (cod_produto, data_vigencia),
            um=True,
        )
        if not vigentes or vigentes["total"] == 0:
            flash(
                "Não é possível remover: o produto não pode ficar sem preço vigente.",
                "danger",
            )
            return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))

        executar(
            u, s,
            "DELETE FROM historico_precos WHERE cod_produto = %s AND data_vigencia = %s::DATE",
            (cod_produto, data_vigencia),
        )
        flash("Registro de preço removido.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))


@produtos_bp.route("/<int:cod_produto>/remover", methods=["POST"])
@gerente_obrigatorio
def remover(cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        refs = consultar(
            u, s,
            """
            SELECT
                (SELECT COUNT(*) FROM fornece WHERE cod_produto = %s) AS qtd_forn,
                (SELECT COUNT(*) FROM contem WHERE cod_produto = %s) AS qtd_ped,
                (SELECT COUNT(*) FROM armazena WHERE cod_produto = %s) AS qtd_est
            """,
            (cod_produto, cod_produto, cod_produto),
            um=True,
        )
        usos = []
        if refs:
            if refs["qtd_forn"] > 0:
                usos.append(f"{refs['qtd_forn']} vínculo(s) com fornecedor")
            if refs["qtd_ped"] > 0:
                usos.append(f"{refs['qtd_ped']} item(ns) de pedido")
            if refs["qtd_est"] > 0:
                usos.append(f"{refs['qtd_est']} registro(s) de estoque")

        if usos:
            flash(
                "Não é possível remover este produto pois ele é referenciado por: " + ", ".join(usos) + ".",
                "danger",
            )
            return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))

        executar(u, s, "DELETE FROM produtos WHERE cod_produto = %s", (cod_produto,))
        flash("Produto removido com sucesso.", "success")
        return redirect(url_for("produtos.listar"))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        return redirect(url_for("produtos.detalhe", cod_produto=cod_produto))
