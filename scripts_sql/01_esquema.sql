-- =====================================================================
-- Bem Fluído | Etapa 1: criação do esquema
-- Execução: conectado ao banco Bem_Fluido pelo Query Tool.
-- Atenção: DROP SCHEMA usa CASCADE e remove os objetos existentes.
-- =====================================================================

DROP SCHEMA IF EXISTS bem_fluido CASCADE;
CREATE SCHEMA bem_fluido;
SET search_path TO bem_fluido;

-- ---------------------------------------------------------------------
-- CLIENTES E ESPECIALIZAÇÃO
-- A disjunção é imposta por gatilhos; a totalidade é verificada no script 04.
-- ---------------------------------------------------------------------
CREATE TABLE clientes (
    cod_cliente  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email        VARCHAR(150) NOT NULL UNIQUE,
    rua          VARCHAR(150) NOT NULL,
    numero       VARCHAR(10)  NOT NULL,
    bairro       VARCHAR(80)  NOT NULL,
    cidade       VARCHAR(80)  NOT NULL,
    cep          CHAR(8)      NOT NULL CHECK (cep ~ '^[0-9]{8}$')
);

CREATE TABLE telefones_cliente (
    cod_cliente  INTEGER     NOT NULL
        REFERENCES clientes (cod_cliente) ON DELETE CASCADE,
    telefone     VARCHAR(20) NOT NULL,
    PRIMARY KEY (cod_cliente, telefone)
);

CREATE TABLE pessoas_fisicas (
    cod_cliente  INTEGER      PRIMARY KEY
        REFERENCES clientes (cod_cliente) ON DELETE CASCADE,
    nome         VARCHAR(150) NOT NULL,
    cpf          CHAR(11)     NOT NULL UNIQUE CHECK (cpf ~ '^[0-9]{11}$')
);

CREATE TABLE pessoas_juridicas (
    cod_cliente   INTEGER      PRIMARY KEY
        REFERENCES clientes (cod_cliente) ON DELETE CASCADE,
    razao_social  VARCHAR(150) NOT NULL,
    cnpj          CHAR(14)     NOT NULL UNIQUE CHECK (cnpj ~ '^[0-9]{14}$')
);

-- ---------------------------------------------------------------------
-- PEDIDOS E TRANSAÇÕES
-- ---------------------------------------------------------------------
CREATE TABLE pedidos (
    cod_pedido        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    data_solicitacao  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valor_total       NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    status_logistico  VARCHAR(20)   NOT NULL DEFAULT 'PENDENTE'
        CHECK (status_logistico IN ('PENDENTE', 'SEPARACAO', 'ENVIADO',
                                    'ENTREGUE', 'CANCELADO')),
    cod_cliente       INTEGER       NOT NULL
        REFERENCES clientes (cod_cliente) ON DELETE RESTRICT
);

CREATE TABLE transacoes_financeiras (
    num_transacao       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    data_transacao      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valor               NUMERIC(12,2) NOT NULL CHECK (valor > 0),
    forma_pagamento     VARCHAR(20)   NOT NULL
        CHECK (forma_pagamento IN ('PIX', 'BOLETO', 'CARTAO_CREDITO',
                                   'CARTAO_DEBITO', 'TRANSFERENCIA')),
    situacao_pagamento  VARCHAR(20)   NOT NULL DEFAULT 'PENDENTE'
        CHECK (situacao_pagamento IN ('PENDENTE', 'APROVADO',
                                      'RECUSADO', 'ESTORNADO')),
    cod_pedido          INTEGER       NOT NULL
        REFERENCES pedidos (cod_pedido) ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- FORNECEDORES
-- ---------------------------------------------------------------------
CREATE TABLE fornecedores (
    cod_fornecedor  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    razao_social    VARCHAR(150) NOT NULL,
    cnpj            CHAR(14)     NOT NULL UNIQUE CHECK (cnpj ~ '^[0-9]{14}$'),
    telefone        VARCHAR(20),
    email           VARCHAR(150),
    rua             VARCHAR(150) NOT NULL,
    numero          VARCHAR(10)  NOT NULL,
    bairro          VARCHAR(80)  NOT NULL,
    cidade          VARCHAR(80)  NOT NULL,
    cep             CHAR(8)      NOT NULL CHECK (cep ~ '^[0-9]{8}$')
);

-- Entidade fraca: contatos de fornecedores.
CREATE TABLE contatos_fornecedor (
    cod_fornecedor      INTEGER NOT NULL
        REFERENCES fornecedores (cod_fornecedor) ON DELETE CASCADE,
    seq_contato         INTEGER NOT NULL CHECK (seq_contato > 0),
    nome_representante  VARCHAR(150) NOT NULL,
    cargo               VARCHAR(80),
    telefone            VARCHAR(20),
    email               VARCHAR(150),
    PRIMARY KEY (cod_fornecedor, seq_contato)
);

-- ---------------------------------------------------------------------
-- PRODUTOS E HISTÓRICO DE PREÇOS
-- ---------------------------------------------------------------------
CREATE TABLE produtos (
    cod_produto  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome         VARCHAR(150) NOT NULL,
    desc_tecnica TEXT,
    fabricante   VARCHAR(100) NOT NULL,
    categoria    VARCHAR(60)  NOT NULL
);

-- Entidade fraca: histórico de preços.
CREATE TABLE historico_precos (
    cod_produto    INTEGER NOT NULL
        REFERENCES produtos (cod_produto) ON DELETE CASCADE,
    data_vigencia  DATE    NOT NULL,
    valor_venda    NUMERIC(12,2) NOT NULL CHECK (valor_venda > 0),
    PRIMARY KEY (cod_produto, data_vigencia)
);

-- ---------------------------------------------------------------------
-- DEPÓSITOS
-- ---------------------------------------------------------------------
CREATE TABLE depositos (
    cod_deposito  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome          VARCHAR(100) NOT NULL,
    rua           VARCHAR(150) NOT NULL,
    numero        VARCHAR(10)  NOT NULL,
    bairro        VARCHAR(80)  NOT NULL,
    cidade        VARCHAR(80)  NOT NULL,
    cep           CHAR(8)      NOT NULL CHECK (cep ~ '^[0-9]{8}$')
);

-- ---------------------------------------------------------------------
-- RELACIONAMENTOS N:M
-- ---------------------------------------------------------------------
CREATE TABLE fornece (
    cod_fornecedor  INTEGER NOT NULL
        REFERENCES fornecedores (cod_fornecedor) ON DELETE RESTRICT,
    cod_produto     INTEGER NOT NULL
        REFERENCES produtos (cod_produto) ON DELETE RESTRICT,
    preco_custo     NUMERIC(12,2) NOT NULL CHECK (preco_custo > 0),
    PRIMARY KEY (cod_fornecedor, cod_produto)
);

CREATE TABLE contem (
    cod_pedido     INTEGER NOT NULL
        REFERENCES pedidos (cod_pedido) ON DELETE CASCADE,
    cod_produto    INTEGER NOT NULL
        REFERENCES produtos (cod_produto) ON DELETE RESTRICT,
    qtd_adquirida  INTEGER NOT NULL CHECK (qtd_adquirida > 0),
    pr_unitario    NUMERIC(12,2) NOT NULL CHECK (pr_unitario > 0),
    PRIMARY KEY (cod_pedido, cod_produto)
);

CREATE TABLE armazena (
    cod_produto        INTEGER NOT NULL
        REFERENCES produtos (cod_produto) ON DELETE RESTRICT,
    cod_deposito       INTEGER NOT NULL
        REFERENCES depositos (cod_deposito) ON DELETE RESTRICT,
    data_hora_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    qtd_estoque        INTEGER   NOT NULL CHECK (qtd_estoque >= 0),
    PRIMARY KEY (cod_produto, cod_deposito, data_hora_registro)
);

-- ---------------------------------------------------------------------
-- ÍNDICES EM CHAVES ESTRANGEIRAS (o PostgreSQL não os cria automaticamente)
-- ---------------------------------------------------------------------
CREATE INDEX idx_pedidos_cliente   ON pedidos (cod_cliente);
CREATE INDEX idx_transacoes_pedido ON transacoes_financeiras (cod_pedido);
CREATE INDEX idx_contem_produto    ON contem (cod_produto);
CREATE INDEX idx_fornece_produto   ON fornece (cod_produto);
CREATE INDEX idx_armazena_deposito ON armazena (cod_deposito);