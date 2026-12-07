"""
Módulo de conexão com o banco de dados PostgreSQL.
Este módulo fornece funções para abrir conexões,
executar consultas e comandos SQL, e chamar stored procedures.
Ele utiliza a biblioteca psycopg para interagir com o banco de dados.
"""

import psycopg
from psycopg.rows import DictRow, dict_row
from config import Config


def get_conexao(usuario: str, senha: str) -> psycopg.Connection[DictRow]:
    """
    Abre uma conexão com o banco de dados PostgreSQL usando as credenciais fornecidas.
    Parâmetros:
    - usuario: Nome de usuário do banco de dados.
    - senha: Senha do usuário do banco de dados.
    Retorna:
    - Uma conexão ativa com o banco de dados (linhas como dicionários).
    """
    return psycopg.connect(
        host=Config.DB_HOST, port=Config.DB_PORT, dbname=Config.DB_NAME,
        user=usuario, password=senha,
        row_factory=dict_row,
        options=f"-c search_path={Config.DB_SCHEMA},public",
    )


def consultar(
        usuario: str, senha: str, sql: str,
        params: tuple | dict | None = None, um: bool = False
        ) -> DictRow | list[DictRow] | None:
    """
    Executa comandos SELECT.
    - um=False: retorna uma lista de dicionários (várias linhas).
    - um=True: retorna apenas um dicionário ou None (uma linha).
    """
    with get_conexao(usuario, senha) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if um else cur.fetchall()


def executar(
        usuario: str, senha: str, sql: str, params: tuple | dict | None = None
        ) -> int:
    """
    Executa INSERT, UPDATE ou DELETE.
    Faz commit automático ao sair do bloco 'with' e retorna a qtd de linhas afetadas.
    """
    with get_conexao(usuario, senha) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.rowcount


def chamar_procedure(
        usuario: str, senha: str, nome_procedure: str, params: tuple = ()
        ) -> DictRow | None:
    """
    Executa uma STORED PROCEDURE no PostgreSQL usando CALL.
    Em procedures com parâmetro OUT, passe None nessa posição;
    o valor gerado volta em um dicionário.
    """
    placeholders = ", ".join(["%s"] * len(params))
    sql = f"CALL {nome_procedure}({placeholders})"

    with get_conexao(usuario, senha) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description:
                return cur.fetchone()
            return None
