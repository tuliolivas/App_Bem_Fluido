-- =====================================================================
-- Bem Fluído | Etapa 6(a): procedures e gatilhos
-- Ordem: depois do povoamento (03) e antes de 06c (privilégios).
-- =====================================================================

SET search_path TO bem_fluido;

-- ---------------------------------------------------------------------
-- PROCEDURE: inclui um item em pedido pendente sem tentativa financeira.
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE adicionar_item_pedido(
    p_cod_pedido INTEGER, p_cod_produto INTEGER, p_quantidade INTEGER
)
LANGUAGE plpgsql AS $$
DECLARE v_preco NUMERIC(12,2);
BEGIN
    IF p_quantidade IS NULL OR p_quantidade <= 0 THEN
        RAISE EXCEPTION 'A quantidade deve ser maior que zero';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pedidos p
        WHERE p.cod_pedido = p_cod_pedido
          AND p.status_logistico = 'PENDENTE'
          AND NOT EXISTS (
              SELECT 1 FROM transacoes_financeiras t
              WHERE t.cod_pedido = p.cod_pedido
          )
    ) THEN
        RAISE EXCEPTION 'Pedido invalido para adicionar itens';
    END IF;

    IF EXISTS (
        SELECT 1 FROM contem
        WHERE cod_pedido = p_cod_pedido
          AND cod_produto = p_cod_produto
    ) THEN
        UPDATE contem SET qtd_adquirida = qtd_adquirida + p_quantidade
        WHERE cod_pedido = p_cod_pedido
          AND cod_produto = p_cod_produto;
    ELSE
        SELECT valor_venda INTO v_preco FROM historico_precos
        WHERE cod_produto = p_cod_produto
          AND data_vigencia <= CURRENT_DATE
        ORDER BY data_vigencia DESC
        LIMIT 1;

        IF v_preco IS NULL THEN
            RAISE EXCEPTION 'O produto nao possui preco vigente';
        END IF;

        INSERT INTO contem (cod_pedido, cod_produto, qtd_adquirida, pr_unitario)
        VALUES (p_cod_pedido, p_cod_produto, p_quantidade, v_preco);
    END IF;
END;
$$;

REVOKE ALL ON PROCEDURE
    bem_fluido.adicionar_item_pedido(INTEGER, INTEGER, INTEGER)
    FROM PUBLIC;
-- O GRANT EXECUTE desta procedure está no script 06c.

-- ---------------------------------------------------------------------
-- GATILHO INDEPENDENTE: valida transições do status logístico.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_validar_transicao_status_pedido()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status_logistico = NEW.status_logistico
       OR (OLD.status_logistico = 'PENDENTE'
           AND NEW.status_logistico IN ('SEPARACAO', 'CANCELADO'))
       OR (OLD.status_logistico = 'SEPARACAO'
           AND NEW.status_logistico IN ('ENVIADO', 'CANCELADO'))
       OR (OLD.status_logistico = 'ENVIADO'
           AND NEW.status_logistico = 'ENTREGUE') THEN
        RETURN NEW;
    END IF;

    RAISE EXCEPTION 'Transicao de status invalida: % -> %',
        OLD.status_logistico, NEW.status_logistico;
END;
$$;

DROP TRIGGER IF EXISTS trg_validar_transicao_status_pedido ON pedidos;
CREATE TRIGGER trg_validar_transicao_status_pedido
    BEFORE UPDATE OF status_logistico ON pedidos
    FOR EACH ROW
    EXECUTE FUNCTION fn_validar_transicao_status_pedido();

-- ---------------------------------------------------------------------
-- PROCEDURE: cria um pedido PENDENTE já com o primeiro item.
-- O pedido nunca fica vazio: se o item falhar, nada é criado.
-- Uso: CALL criar_pedido(cod_cliente, cod_produto, quantidade, NULL);
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE criar_pedido(
    p_cod_cliente INTEGER, p_cod_produto INTEGER, p_quantidade INTEGER,
    OUT p_cod_pedido INTEGER
)
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM clientes WHERE cod_cliente = p_cod_cliente) THEN
        RAISE EXCEPTION 'Cliente inexistente';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM produtos WHERE cod_produto = p_cod_produto) THEN
        RAISE EXCEPTION 'Produto inexistente';
    END IF;

    INSERT INTO pedidos (cod_cliente)
    VALUES (p_cod_cliente)
    RETURNING cod_pedido INTO p_cod_pedido;

    CALL adicionar_item_pedido(p_cod_pedido, p_cod_produto, p_quantidade);
END;
$$;

REVOKE ALL ON PROCEDURE
    bem_fluido.criar_pedido(INTEGER, INTEGER, INTEGER, INTEGER)
    FROM PUBLIC;

-- ---------------------------------------------------------------------
-- PROCEDURE: registra uma tentativa de pagamento PENDENTE com o total do
-- pedido. Recusa pedido inexistente, cancelado, sem itens ou que já tenha
-- pagamento pendente ou aprovado.
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE registrar_pagamento(
    p_cod_pedido INTEGER, p_forma_pagamento VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_status VARCHAR(20);
    v_total  NUMERIC(12,2);
BEGIN
    IF p_forma_pagamento IS NULL OR p_forma_pagamento NOT IN
       ('PIX', 'BOLETO', 'CARTAO_CREDITO', 'CARTAO_DEBITO', 'TRANSFERENCIA') THEN
        RAISE EXCEPTION 'Forma de pagamento invalida';
    END IF;

    SELECT status_logistico, valor_total INTO v_status, v_total
    FROM pedidos WHERE cod_pedido = p_cod_pedido FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Pedido inexistente';
    END IF;

    IF v_status = 'CANCELADO' THEN
        RAISE EXCEPTION 'Pedido cancelado nao aceita pagamento';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM contem WHERE cod_pedido = p_cod_pedido) THEN
        RAISE EXCEPTION 'Pedido sem itens nao aceita pagamento';
    END IF;

    IF EXISTS (
        SELECT 1 FROM transacoes_financeiras
        WHERE cod_pedido = p_cod_pedido
          AND situacao_pagamento IN ('PENDENTE', 'APROVADO')
    ) THEN
        RAISE EXCEPTION 'Pedido ja possui pagamento pendente ou aprovado';
    END IF;

    INSERT INTO transacoes_financeiras
        (cod_pedido, valor, forma_pagamento, situacao_pagamento)
    VALUES (p_cod_pedido, v_total, p_forma_pagamento, 'PENDENTE');
END;
$$;

REVOKE ALL ON PROCEDURE
    bem_fluido.registrar_pagamento(INTEGER, VARCHAR)
    FROM PUBLIC;

-- ---------------------------------------------------------------------
-- PROCEDURE: cancela um pedido. O gatilho de transição valida o status.
-- Se a última transação estiver aprovada, registra um estorno como nova
-- transação (mesma convenção do povoamento).
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE cancelar_pedido(p_cod_pedido INTEGER)
LANGUAGE plpgsql AS $$
DECLARE
    v_ultima transacoes_financeiras%ROWTYPE;
BEGIN
    PERFORM 1 FROM pedidos WHERE cod_pedido = p_cod_pedido FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Pedido inexistente';
    END IF;

    UPDATE pedidos SET status_logistico = 'CANCELADO'
    WHERE cod_pedido = p_cod_pedido;

    SELECT * INTO v_ultima FROM transacoes_financeiras
    WHERE cod_pedido = p_cod_pedido
    ORDER BY data_transacao DESC, num_transacao DESC
    LIMIT 1;

    IF FOUND AND v_ultima.situacao_pagamento = 'APROVADO' THEN
        INSERT INTO transacoes_financeiras
            (cod_pedido, valor, forma_pagamento, situacao_pagamento)
        VALUES (p_cod_pedido, v_ultima.valor, v_ultima.forma_pagamento, 'ESTORNADO');
    END IF;
END;
$$;

REVOKE ALL ON PROCEDURE
    bem_fluido.cancelar_pedido(INTEGER)
    FROM PUBLIC;

-- ---------------------------------------------------------------------
-- PROCEDURES: cadastro de cliente em uma única chamada (cliente + subtipo
-- + telefone opcional). Uso: CALL cadastrar_cliente_pf(..., NULL);
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE cadastrar_cliente_pf(
    p_email VARCHAR, p_rua VARCHAR, p_numero VARCHAR, p_bairro VARCHAR,
    p_cidade VARCHAR, p_cep CHAR, p_nome VARCHAR, p_cpf CHAR,
    p_telefone VARCHAR, OUT p_cod_cliente INTEGER
)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO clientes (email, rua, numero, bairro, cidade, cep)
    VALUES (p_email, p_rua, p_numero, p_bairro, p_cidade, p_cep)
    RETURNING cod_cliente INTO p_cod_cliente;

    INSERT INTO pessoas_fisicas (cod_cliente, nome, cpf)
    VALUES (p_cod_cliente, p_nome, p_cpf);

    IF p_telefone IS NOT NULL THEN
        INSERT INTO telefones_cliente (cod_cliente, telefone)
        VALUES (p_cod_cliente, p_telefone);
    END IF;
END;
$$;

CREATE OR REPLACE PROCEDURE cadastrar_cliente_pj(
    p_email VARCHAR, p_rua VARCHAR, p_numero VARCHAR, p_bairro VARCHAR,
    p_cidade VARCHAR, p_cep CHAR, p_razao_social VARCHAR, p_cnpj CHAR,
    p_telefone VARCHAR, OUT p_cod_cliente INTEGER
)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO clientes (email, rua, numero, bairro, cidade, cep)
    VALUES (p_email, p_rua, p_numero, p_bairro, p_cidade, p_cep)
    RETURNING cod_cliente INTO p_cod_cliente;

    INSERT INTO pessoas_juridicas (cod_cliente, razao_social, cnpj)
    VALUES (p_cod_cliente, p_razao_social, p_cnpj);

    IF p_telefone IS NOT NULL THEN
        INSERT INTO telefones_cliente (cod_cliente, telefone)
        VALUES (p_cod_cliente, p_telefone);
    END IF;
END;
$$;

REVOKE ALL ON PROCEDURE
    bem_fluido.cadastrar_cliente_pf(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, CHAR, VARCHAR, CHAR, VARCHAR, INTEGER)
    FROM PUBLIC;
REVOKE ALL ON PROCEDURE
    bem_fluido.cadastrar_cliente_pj(VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, CHAR, VARCHAR, CHAR, VARCHAR, INTEGER)
    FROM PUBLIC;