"""
Aplicação principal Flask - Fase 2 (Login, Sessão, Papel e CSRF).
"""

from flask import Flask, flash, g, redirect, render_template, request, url_for
from auth import (
    entrar,
    gerente_obrigatorio,
    login_obrigatorio,
    sair,
    sessao_atual,
    verificar_csrf,
)
from config import Config

app = Flask(__name__)
app.config.from_object(Config)


@app.before_request
def antes_da_requisicao():
    # Ignora arquivos estáticos para não renovar sessão desnecessariamente
    if request.endpoint == "static":
        return
    g.sessao = sessao_atual()
    verificar_csrf()


@app.context_processor
def injetar_variaveis_globais():
    """Disponibiliza usuario_logado e csrf_token em todos os templates HTML."""
    if getattr(g, "sessao", None):
        return {
            "usuario_logado": {
                "usuario": g.sessao["usuario"],
                "papel": g.sessao["papel"],
            },
            "csrf_token": g.sessao["csrf_token"],
        }
    return {"usuario_logado": None, "csrf_token": ""}


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.sessao:
        return redirect(url_for("painel"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        if entrar(usuario, senha):
            flash(f"Bem-vindo(a), {usuario}!", "success")
            return redirect(url_for("painel"))

        flash("Usuário ou senha inválidos.", "danger")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_obrigatorio
def logout():
    sair()
    flash("Você saiu do sistema.", "info")
    return redirect(url_for("login"))


@app.route("/")
@login_obrigatorio
def painel():
    return render_template("painel.html")


@app.route("/teste-escrita", methods=["POST"])
@gerente_obrigatorio
def teste_escrita():
    flash("Operação de escrita autorizada com sucesso (papel: gerente)!", "success")
    return redirect(url_for("painel"))


if __name__ == "__main__":
    app.run(debug=True)
