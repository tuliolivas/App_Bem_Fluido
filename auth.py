"""
Módulo de autenticação, controle de sessão em memória, papéis e CSRF.
"""

from datetime import datetime, timedelta
from functools import wraps
import secrets
from flask import abort, flash, g, redirect, request, session, url_for
import psycopg
from db import consultar


# Armazenamento em memória no servidor: {sid: dados_da_sessao}
_SESSOES: dict[str, dict] = {}
TEMPO_EXPIRACAO = timedelta(minutes=30)


def entrar(usuario: str, senha: str) -> bool:
    """
    Valida as credenciais conectando ao PostgreSQL, descobre o papel
    e cria a sessão em memória no servidor.
    Só entram usuários que pertencem ao grupo 'gerente' ou 'estagiario'.
    """
    if not usuario or not senha:
        return False
    try:
        resultado = consultar(
            usuario, senha,
            """SELECT pg_has_role(current_user, 'gerente', 'member') AS eh_gerente,
                      pg_has_role(current_user, 'estagiario', 'member') AS eh_estagiario;""",
            um=True
        )
    except psycopg.OperationalError:
        return False
    if resultado is None or not (resultado["eh_gerente"] or resultado["eh_estagiario"]):
        return False
    papel = "gerente" if resultado["eh_gerente"] else "estagiario"
    sid = secrets.token_urlsafe(32)

    _SESSOES[sid] = {
        "usuario": usuario,
        "senha": senha,
        "papel": papel,
        "csrf_token": secrets.token_urlsafe(32),
        "ultimo_acesso": datetime.now(),
    }

    session.clear()  # descarta qualquer sessão anterior (evita fixação de sessão)
    session["sid"] = sid
    return True


def sair() -> None:
    """Remove a sessão do servidor e limpa o cookie do navegador."""
    sid = session.pop("sid", None)
    if sid:
        _SESSOES.pop(sid, None)


def sessao_atual() -> dict | None:
    """
    Recupera a sessão ativa a partir do cookie 'sid'.
    Descarta se estiver expirada (30 min de inatividade) e renova o horário de acesso.
    """
    sid = session.get("sid")
    if not sid or sid not in _SESSOES:
        return None

    dados = _SESSOES[sid]
    agora = datetime.now()

    if agora - dados["ultimo_acesso"] > TEMPO_EXPIRACAO:
        _SESSOES.pop(sid, None)
        session.pop("sid", None)
        flash("Sua sessão expirou por inatividade. Entre novamente.", "warning")
        return None

    dados["ultimo_acesso"] = agora
    return dados


def credenciais() -> tuple[str, str]:
    """
    Usuário e senha da sessão atual, para repassar às funções do db.py:
        consultar(*credenciais(), "SELECT ...")
    Só use dentro de rotas protegidas por @login_obrigatorio ou @gerente_obrigatorio.
    """
    return g.sessao["usuario"], g.sessao["senha"]


def verificar_csrf() -> None:
    """
    Valida o token CSRF em toda requisição POST quando há usuário autenticado.
    """
    if request.method != "POST" or not g.sessao:
        return

    token_enviado = request.form.get("csrf_token", "")
    token_esperado = g.sessao["csrf_token"]

    # Compara em bytes: compare_digest recusa texto com caracteres não-ASCII
    if not secrets.compare_digest(token_enviado.encode(), token_esperado.encode()):
        abort(403, description="Token CSRF inválido ou ausente.")


def login_obrigatorio(f):
    """Decorador que exige usuário autenticado."""
    @wraps(f)
    def envoltorio(*args, **kwargs):
        if not g.sessao:
            flash("Faça login para continuar.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return envoltorio


def gerente_obrigatorio(f):
    """Decorador que exige usuário autenticado com papel 'gerente'."""
    @wraps(f)
    def envoltorio(*args, **kwargs):
        if not g.sessao:
            flash("Faça login para continuar.", "warning")
            return redirect(url_for("login"))
        if g.sessao["papel"] != "gerente":
            flash("Acesso negado: ação exclusiva para gerentes.", "danger")
            return redirect(url_for("painel.index"))
        return f(*args, **kwargs)
    return envoltorio
