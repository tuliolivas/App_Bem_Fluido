-- =====================================================================
-- Bem Fluído | Etapa 6(c): concessão de privilégios
-- =====================================================================

GRANT CONNECT ON DATABASE "Bem_Fluido" TO gerente, estagiario;

-- ---------------------------------------------------------------------
-- GERENTE: operações DML nos objetos existentes e criação no schema.
-- ---------------------------------------------------------------------
GRANT USAGE, CREATE ON SCHEMA bem_fluido TO gerente;
GRANT SELECT, INSERT, UPDATE, DELETE
    ON ALL TABLES IN SCHEMA bem_fluido TO gerente;
GRANT USAGE, SELECT, UPDATE
    ON ALL SEQUENCES IN SCHEMA bem_fluido TO gerente;

-- ---------------------------------------------------------------------
-- ESTAGIÁRIO: leitura das tabelas e views existentes.
-- ---------------------------------------------------------------------
GRANT USAGE ON SCHEMA bem_fluido TO estagiario;
GRANT SELECT ON ALL TABLES IN SCHEMA bem_fluido TO estagiario;

-- ---------------------------------------------------------------------
-- PROCEDURES: execução restrita ao gerente (o estagiário só lê).
-- ---------------------------------------------------------------------
GRANT EXECUTE ON PROCEDURE
    bem_fluido.adicionar_item_pedido(INTEGER, INTEGER, INTEGER),
    bem_fluido.criar_pedido(INTEGER, INTEGER, INTEGER, INTEGER),
    bem_fluido.registrar_pagamento(INTEGER, VARCHAR),
    bem_fluido.cancelar_pedido(INTEGER),
    bem_fluido.cadastrar_cliente_pf(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, CHAR, VARCHAR, CHAR, VARCHAR, INTEGER),
    bem_fluido.cadastrar_cliente_pj(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, CHAR, VARCHAR, CHAR, VARCHAR, INTEGER)
    TO gerente;