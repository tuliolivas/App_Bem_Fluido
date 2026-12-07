"""
Arquivo de teste de conexão com o banco de dados PostgreSQL usando psycopg.
Este script tenta se conectar ao banco de dados com diferentes combinações de usuário e senha.
"""
import psycopg
from db import get_conexao

USUARIOS = [("mariana", "123"), ("pedro", "321"), ("pedro", "errada")]

for usuario, senha in USUARIOS:
    print(f"\n================ {usuario.upper()} ================")
    try:
        with get_conexao(usuario, senha) as conn:
            with conn.cursor() as cur:
                # 1) Quem sou eu?
                cur.execute("SELECT current_user AS eu;")
                print("1) Quem sou eu?:", cur.fetchone()["eu"])

                # 2) Sou gerente?
                cur.execute("SELECT pg_has_role(current_user, 'gerente', 'member') AS eh_gerente;")
                print("2) Sou gerente?:", cur.fetchone()["eh_gerente"])

                # 3) Leitura -> contar linhas de vw_painel_pedidos e vw_preco_vigente
                for view in ("vw_painel_pedidos", "vw_preco_vigente"):
                    try:
                        cur.execute(f"SELECT COUNT(*) AS total FROM {view};")
                        total = cur.fetchone()["total"]
                        print(f"3) Leitura {view}: {total} linha(s)")
                    except psycopg.Error as e:
                        conn.rollback()  # Limpa a transação abortada para continuar testando
                        print(f"3) Leitura {view}: NEGADA ({e.diag.message_primary})")

                # 4) Escrita -> CALL criar_pedido(9, 1, 2, NULL), sempre desfeita com rollback
                try:
                    cur.execute("CALL criar_pedido(%s, %s, %s, %s);", (9, 1, 2, None))
                    retorno = cur.fetchone() if cur.description else None
                    conn.rollback()  # É só um teste: desfaz para não gravar o pedido
                    print(f"4) Escrita CALL criar_pedido: SUCESSO, desfeita (retorno={retorno})")
                except psycopg.Error as e:
                    conn.rollback()
                    print(f"4) Escrita CALL criar_pedido: NEGADA ({e.diag.message_primary})")

    except psycopg.OperationalError as e:
        print("Falha de conexão:", e)
