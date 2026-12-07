-- =====================================================================
-- Bem Fluído | Etapa 2: gatilhos de integridade
-- Pré-requisito: criar o esquema em 01 - esquema.sql.
-- Execução: conecte-se ao banco Bem_Fluido pelo Query Tool.
-- =====================================================================

SET search_path TO bem_fluido;

-- ---------------------------------------------------------------------
-- CLIENTES E SUBTIPOS
-- Impede que um cliente seja PF e PJ ao mesmo tempo.
-- A totalidade é verificada em 04 - verificacao.sql.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_validar_pessoa_fisica() RETURNS trigger AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pessoas_juridicas
        WHERE cod_cliente = NEW.cod_cliente
    ) THEN
        RAISE EXCEPTION 'Cliente % ja e Pessoa Juridica', NEW.cod_cliente;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION fn_validar_pessoa_juridica() RETURNS trigger AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pessoas_fisicas
        WHERE cod_cliente = NEW.cod_cliente
    ) THEN
        RAISE EXCEPTION 'Cliente % ja e Pessoa Fisica', NEW.cod_cliente;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_pf_exclusiva
    BEFORE INSERT OR UPDATE OF cod_cliente ON pessoas_fisicas
    FOR EACH ROW EXECUTE FUNCTION fn_validar_pessoa_fisica();

CREATE TRIGGER trg_pj_exclusiva
    BEFORE INSERT OR UPDATE OF cod_cliente ON pessoas_juridicas
    FOR EACH ROW EXECUTE FUNCTION fn_validar_pessoa_juridica();

-- ---------------------------------------------------------------------
-- PEDIDOS E ITENS
-- Mantém pedidos.valor_total igual à soma dos itens em contem.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_recalcula_total_pedido() RETURNS trigger AS $$
DECLARE
        v_cod_pedido INTEGER;
BEGIN
        IF TG_OP = 'DELETE' THEN
            v_cod_pedido := OLD.cod_pedido;
        ELSE
            v_cod_pedido := NEW.cod_pedido;
        END IF;

        UPDATE pedidos
           SET valor_total = (
               SELECT COALESCE(SUM(qtd_adquirida * pr_unitario), 0)
               FROM contem
               WHERE cod_pedido = v_cod_pedido
           )
         WHERE cod_pedido = v_cod_pedido;

        IF TG_OP = 'UPDATE' AND OLD.cod_pedido <> NEW.cod_pedido THEN
            UPDATE pedidos
               SET valor_total = (
                   SELECT COALESCE(SUM(qtd_adquirida * pr_unitario), 0)
                   FROM contem
                   WHERE cod_pedido = OLD.cod_pedido
               )
             WHERE cod_pedido = OLD.cod_pedido;
        END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_contem_total
    AFTER INSERT OR UPDATE OR DELETE ON contem
    FOR EACH ROW EXECUTE FUNCTION fn_recalcula_total_pedido();