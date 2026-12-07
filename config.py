"""
Configurações do aplicativo Flask.
Este módulo define a classe Config,
que centraliza as configurações do aplicativo:
a chave secreta e os dados de conexão com o PostgreSQL.
O usuário e a senha do banco NÃO ficam aqui: vêm do login de cada pessoa.
"""

import os


class Config:
    """Classe de configuração para o aplicativo Flask."""
    # Chave secreta usada pelo Flask para sessões, cookies e mensagens flash
    SECRET_KEY = os.getenv("BF_SECRET_KEY", "ufc123")  # Valor padrão só para desenvolvimento local

    # Segurança de cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Dados de conexão com o PostgreSQL
    DB_HOST = os.getenv("BF_DB_HOST", "localhost")
    DB_PORT = os.getenv("BF_DB_PORT", "5432")
    DB_NAME = os.getenv("BF_DB_NAME", "Bem_Fluido")
    DB_SCHEMA = os.getenv("BF_DB_SCHEMA", "bem_fluido")
