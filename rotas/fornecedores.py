from decimal import Decimal, InvalidOperation
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
import psycopg
from auth import gerente_obrigatorio, login_obrigatorio
from db import consultar, executar, get_conexao
from erros import traduzir_erro

fornecedores_bp = Blueprint("fornecedores", __name__, url_prefix="/fornecedores")


@fornecedores_bp.route("/")
@login_obrigatorio
def listar():
    u, s = g.sessao["usuario"], g.sessao["senha"]
    sql = """
        SELECT f.cod_fornecedor, f.razao_social, f.cnpj, f.telefone, f.email, f.cidade,
               COUNT(cf.seq_contato) AS qtd_contatos
        FROM fornecedores f
        LEFT JOIN contatos_fornecedor cf ON cf.cod_fornecedor = f.cod_fornecedor
        GROUP BY f.cod_fornecedor
        ORDER BY f.razao_social
    """
    try:
        fornecedores = consultar(u, s, sql)
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        fornecedores = []

    return render_template("fornecedores/lista.html", fornecedores=fornecedores)


@fornecedores_bp.route("/novo", methods=["GET", "POST"])
@gerente_obrigatorio
def novo():
    if request.method == "POST":
        u, s = g.sessao["usuario"], g.sessao["senha"]
        razao_social = request.form.get("razao_social", "").strip()
        cnpj = request.form.get("cnpj", "").strip()
        telefone = request.form.get("telefone", "").strip() or None
        email = request.form.get("email", "").strip() or None
        rua = request.form.get("rua", "").strip()
        numero = request.form.get("numero", "").strip()
        bairro = request.form.get("bairro", "").strip()
        cidade = request.form.get("cidade", "").strip()
        cep = request.form.get("cep", "").strip()

        rep_nome = request.form.get("rep_nome", "").strip()
        rep_cargo = request.form.get("rep_cargo", "").strip() or None
        rep_telefone = request.form.get("rep_telefone", "").strip() or None
        rep_email = request.form.get("rep_email", "").strip() or None

        if len(cnpj) != 14 or not cnpj.isdigit():
            flash("CNPJ deve conter exatamente 14 dígitos numéricos.", "danger")
            return render_template("fornecedores/form.html", dados=request.form)
        if len(cep) != 8 or not cep.isdigit():
            flash("CEP deve conter exatamente 8 dígitos numéricos.", "danger")
            return render_template("fornecedores/form.html", dados=request.form)

        try:
            with get_conexao(u, s) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO fornecedores
                            (razao_social, cnpj, telefone, email, rua, numero, bairro, cidade, cep)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING cod_fornecedor
                        """,
                        (razao_social, cnpj, telefone, email, rua, numero, bairro, cidade, cep),
                    )
                    row = cur.fetchone()
                    cod_novo = row["cod_fornecedor"] if row else None

                    if rep_nome:
                        cur.execute(
                            """
                            INSERT INTO contatos_fornecedor
                                (cod_fornecedor, seq_contato, nome_representante, cargo, telefone, email)
                            VALUES (%s, 1, %s, %s, %s, %s)
                            """,
                            (cod_novo, rep_nome, rep_cargo, rep_telefone, rep_email),
                        )

            flash("Fornecedor cadastrado com sucesso!", "success")
            return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_novo))
        except psycopg.Error as e:
            flash(traduzir_erro(e), "danger")
            return render_template("fornecedores/form.html", dados=request.form)

    return render_template("fornecedores/form.html", dados={})


@fornecedores_bp.route("/<int:cod_fornecedor>")
@login_obrigatorio
def detalhe(cod_fornecedor: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        fornecedor = consultar(
            u, s,
            "SELECT * FROM fornecedores WHERE cod_fornecedor = %s",
            (cod_fornecedor,),
            um=True,
        )
        if not fornecedor:
            abort(404)

        contatos = consultar(
            u, s,
            """
            SELECT * FROM contatos_fornecedor
            WHERE cod_fornecedor = %s
            ORDER BY seq_contato
            """,
            (cod_fornecedor,),
        )
        produtos = consultar(
            u, s,
            """
            SELECT p.cod_produto, p.nome, p.categoria, f.preco_custo,
                   vp.valor_venda AS preco_venda_atual
            FROM fornece f
            JOIN produtos p ON p.cod_produto = f.cod_produto
            LEFT JOIN vw_preco_vigente vp ON vp.cod_produto = p.cod_produto
            WHERE f.cod_fornecedor = %s
            ORDER BY p.nome
            """,
            (cod_fornecedor,),
        )
        disponiveis = consultar(
            u, s,
            """
            SELECT p.cod_produto, p.nome, vp.valor_venda
            FROM produtos p
            LEFT JOIN vw_preco_vigente vp ON vp.cod_produto = p.cod_produto
            WHERE p.cod_produto NOT IN (
                SELECT cod_produto FROM fornece WHERE cod_fornecedor = %s
            )
            ORDER BY p.nome
            """,
            (cod_fornecedor,),
        )
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        abort(500)

    return render_template(
        "fornecedores/detalhe.html",
        fornecedor=fornecedor,
        contatos=contatos,
        produtos=produtos,
        disponiveis=disponiveis,
    )


@fornecedores_bp.route("/<int:cod_fornecedor>/contatos", methods=["POST"])
@gerente_obrigatorio
def adicionar_contato(cod_fornecedor: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    nome = request.form.get("nome_representante", "").strip()
    cargo = request.form.get("cargo", "").strip() or None
    telefone = request.form.get("telefone", "").strip() or None
    email = request.form.get("email", "").strip() or None

    if not nome:
        flash("Informe o nome do representante.", "warning")
        return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))

    try:
        executar(
            u, s,
            """
            INSERT INTO contatos_fornecedor
                (cod_fornecedor, seq_contato, nome_representante, cargo, telefone, email)
            VALUES (
                %s,
                COALESCE((SELECT MAX(seq_contato) FROM contatos_fornecedor WHERE cod_fornecedor = %s), 0) + 1,
                %s, %s, %s, %s
            )
            """,
            (cod_fornecedor, cod_fornecedor, nome, cargo, telefone, email),
        )
        flash("Contato adicionado com sucesso!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))


@fornecedores_bp.route("/<int:cod_fornecedor>/vinculos", methods=["POST"])
@gerente_obrigatorio
def vincular_produto(cod_fornecedor: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    cod_produto = request.form.get("cod_produto", type=int)
    custo_str = request.form.get("preco_custo", "").replace(",", ".").strip()

    try:
        preco_custo = Decimal(custo_str)
        if not cod_produto or preco_custo <= 0:
            raise InvalidOperation()
    except InvalidOperation:
        flash("Selecione um produto e informe um custo válido maior que zero.", "danger")
        return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))

    try:
        # Regra 1 da Seção 9: custo deve ser menor que o preço de venda vigente
        preco_vig = consultar(
            u, s,
            "SELECT valor_venda FROM vw_preco_vigente WHERE cod_produto = %s",
            (cod_produto,),
            um=True,
        )
        if preco_vig and preco_custo >= preco_vig["valor_venda"]:
            flash(
                f"Custo inválido: deve ser menor que o preço de venda vigente (R$ {preco_vig['valor_venda']:.2f}).",
                "danger",
            )
            return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))

        executar(
            u, s,
            "INSERT INTO fornece (cod_fornecedor, cod_produto, preco_custo) VALUES (%s, %s, %s)",
            (cod_fornecedor, cod_produto, preco_custo),
        )
        flash("Produto vinculado ao fornecedor com sucesso!", "success")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")

    return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))


@fornecedores_bp.route("/<int:cod_fornecedor>/contatos/<int:seq_contato>/remover", methods=["POST"])
@gerente_obrigatorio
def remover_contato(cod_fornecedor: int, seq_contato: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        executar(
            u, s,
            "DELETE FROM contatos_fornecedor WHERE cod_fornecedor = %s AND seq_contato = %s",
            (cod_fornecedor, seq_contato),
        )
        flash("Contato removido com sucesso.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))


@fornecedores_bp.route("/<int:cod_fornecedor>/vinculos/<int:cod_produto>/remover", methods=["POST"])
@gerente_obrigatorio
def remover_vinculo(cod_fornecedor: int, cod_produto: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        executar(
            u, s,
            "DELETE FROM fornece WHERE cod_fornecedor = %s AND cod_produto = %s",
            (cod_fornecedor, cod_produto),
        )
        flash("Vínculo de fornecimento removido.", "info")
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
    return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))


@fornecedores_bp.route("/<int:cod_fornecedor>/remover", methods=["POST"])
@gerente_obrigatorio
def remover(cod_fornecedor: int):
    u, s = g.sessao["usuario"], g.sessao["senha"]
    try:
        refs = consultar(
            u, s,
            "SELECT COUNT(*) AS total FROM fornece WHERE cod_fornecedor = %s",
            (cod_fornecedor,),
            um=True,
        )
        total = refs["total"] if refs else 0
        if total > 0:
            flash(
                f"Não é possível remover este fornecedor: ele está vinculado a {total} produto(s).",
                "danger",
            )
            return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))

        executar(u, s, "DELETE FROM fornecedores WHERE cod_fornecedor = %s", (cod_fornecedor,))
        flash("Fornecedor removido com sucesso.", "success")
        return redirect(url_for("fornecedores.listar"))
    except psycopg.Error as e:
        flash(traduzir_erro(e), "danger")
        return redirect(url_for("fornecedores.detalhe", cod_fornecedor=cod_fornecedor))
