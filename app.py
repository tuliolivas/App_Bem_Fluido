"""
Aplicação principal Flask - Bem Fluído.
"""

import os

from flask import Flask, flash, g, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException
from werkzeug.wrappers import Response

from auth import entrar, login_obrigatorio, sair, sessao_atual, verificar_csrf
from config import Config
from rotas.clientes import clientes_bp
from rotas.depositos import depositos_bp
from rotas.fornecedores import fornecedores_bp
from rotas.painel import painel_bp
from rotas.pedidos import pedidos_bp
from rotas.produtos import produtos_bp
from rotas.relatorios import relatorios_bp
from rotas.integridade import integridade_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(painel_bp)
app.register_blueprint(clientes_bp)
app.register_blueprint(produtos_bp)
app.register_blueprint(fornecedores_bp)
app.register_blueprint(depositos_bp)
app.register_blueprint(pedidos_bp)
app.register_blueprint(relatorios_bp)
app.register_blueprint(integridade_bp)

@app.before_request
def antes_da_requisicao() -> None:
    """Carrega a sessão do usuário e confere o token CSRF nos POST."""
    if request.endpoint == "static":
        return
    g.sessao = sessao_atual()
    verificar_csrf()


@app.after_request
def depois_da_requisicao(resposta: Response) -> Response:
    """Impede que o navegador guarde páginas com dados (botão voltar após sair)."""
    if request.endpoint != "static":
        resposta.headers["Cache-Control"] = "no-store"
    return resposta


@app.context_processor
def injetar_variaveis_globais() -> dict:
    """Disponibiliza o usuário logado e o token CSRF em todos os templates."""
    if getattr(g, "sessao", None):
        return {
            "usuario_logado": {
                "usuario": g.sessao["usuario"],
                "papel": g.sessao["papel"],
            },
            "csrf_token": g.sessao["csrf_token"],
        }
    return {"usuario_logado": None, "csrf_token": ""}


# Páginas de erro amigáveis. Para o 403, vale a descrição enviada por quem chamou abort().
MENSAGENS_ERRO: dict[int, str | None] = {
    403: None,
    404: "Página não encontrada.",
    405: "Esta página não aceita esse tipo de requisição.",
    500: "Erro interno do servidor.",
}


def pagina_erro(erro: HTTPException) -> tuple[str, int]:
    codigo = erro.code or 500
    mensagem = MENSAGENS_ERRO.get(codigo) or erro.description or "Ocorreu um erro."
    return render_template("erro.html", codigo=codigo, mensagem=mensagem), codigo


for _codigo in MENSAGENS_ERRO:
    app.register_error_handler(_codigo, pagina_erro)


@app.route("/login", methods=["GET", "POST"])
def login() -> str | Response:
    if g.sessao:
        return redirect(url_for("painel.index"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        if entrar(usuario, senha):
            flash(f"Bem-vindo(a), {usuario}!", "success")
            return redirect(url_for("painel.index"))

        flash("Usuário ou senha inválidos.", "danger")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_obrigatorio
def logout() -> Response:
    sair()
    flash("Você saiu do sistema.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    debug_ativo = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_ativo)