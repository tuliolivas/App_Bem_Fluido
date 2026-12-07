-- =====================================================================
-- Bem Fluído | Etapa 6(b): criação de roles e logins
-- Pode ser executado mais de uma vez: cria apenas o que ainda não existe.
-- Deve rodar antes do script 06c (que concede privilégios aos roles).
-- =====================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gerente') THEN
        CREATE ROLE gerente;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'estagiario') THEN
        CREATE ROLE estagiario;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mariana') THEN
        CREATE ROLE mariana LOGIN PASSWORD '123' IN ROLE gerente;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pedro') THEN
        CREATE ROLE pedro LOGIN PASSWORD '321' IN ROLE estagiario;
    END IF;
END
$$;