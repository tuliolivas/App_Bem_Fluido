"""
Restaura e popula o banco Bem_Fluido executando todos os scripts SQL na ordem da Seção 5.1 do SDD.
ATENÇÃO: apaga e recria o esquema bem_fluido (todos os dados são perdidos).
Uso: python restaurar_banco.py
"""

from getpass import getpass
from pathlib import Path

import psycopg
from psycopg import sql

from config import Config


PASTA_SQL = Path(__file__).parent / "scripts_sql"

ORDEM_SCRIPTS = [
    "06b_papeis.sql",
    "01_esquema.sql",
    "02_gatilhos.sql",
    "03_povoamento.sql",
    "04_verificacao.sql",
    "05_consultas.sql",
    "06a_procedimentos_gatilhos.sql",
    "06c_privilegios.sql",
]


def garantir_banco_existe(usuario_admin: str, senha_admin: str) -> None:
    """Conecta no banco 'postgres' e cria o Bem_Fluido caso ainda não exista."""
    with psycopg.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        dbname="postgres",
        user=usuario_admin,
        password=senha_admin,
        autocommit=True,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s;",
                (Config.DB_NAME,),
            )
            if cur.fetchone() is None:
                print(f"Criando banco '{Config.DB_NAME}' ...", end=" ")
                cur.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(Config.DB_NAME))
                )
                print("OK")
            else:
                print(f"Banco '{Config.DB_NAME}' já existe.")


def executar_scripts(usuario_admin: str, senha_admin: str) -> bool:
    """Executa os scripts na ordem. Devolve True se todos rodaram sem erro."""
    with psycopg.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        dbname=Config.DB_NAME,
        user=usuario_admin,
        password=senha_admin,
        autocommit=True,
    ) as conn:
        for nome_arquivo in ORDEM_SCRIPTS:
            caminho = PASTA_SQL / nome_arquivo
            if not caminho.exists():
                print(f"[ERRO] Arquivo não encontrado: {caminho}")
                return False

            print(f"Executando: {nome_arquivo} ...", end=" ")
            # utf-8-sig aceita arquivos com ou sem BOM (comum em editores do Windows)
            conteudo_sql = caminho.read_text(encoding="utf-8-sig")
            try:
                with conn.cursor() as cur:
                    cur.execute(conteudo_sql)
            except psycopg.Error as e:
                print("FALHOU")
                print(f"[ERRO] {nome_arquivo}: {e.diag.message_primary}")
                return False
            print("OK")
    return True


def restaurar(usuario_admin: str = "postgres") -> None:
    print(f"Isto vai APAGAR e recriar todos os dados de '{Config.DB_NAME}'.")
    if input("Digite RESTAURAR para continuar: ").strip() != "RESTAURAR":
        print("Cancelado. Nada foi alterado.")
        return

    senha_admin = getpass(f"Senha do superusuário '{usuario_admin}': ")

    try:
        garantir_banco_existe(usuario_admin, senha_admin)
        ok = executar_scripts(usuario_admin, senha_admin)
    except psycopg.OperationalError as e:
        print(f"[ERRO] Não foi possível conectar: {e.diag.message_primary or e}")
        return

    if ok:
        print(f"\nBanco '{Config.DB_NAME}' pronto para uso!")
    else:
        print("\nA restauração foi interrompida. Corrija o erro e rode de novo.")


if __name__ == "__main__":
    restaurar()