-- =====================================================================
-- Bem Fluído | Etapa 4: verificações
-- Pré-requisitos: esquema, gatilhos e povoamento executados.
-- Resultado esperado: cada consulta de integridade retorna zero linhas.
-- =====================================================================

SET search_path TO bem_fluido;

-- 1. Conta as tuplas de cada relação; cada contagem deve ser pelo menos 10.
SELECT 'clientes' AS relacao, COUNT(*) AS tuplas FROM clientes
UNION ALL SELECT 'telefones_cliente',       COUNT(*) FROM telefones_cliente
UNION ALL SELECT 'pessoas_fisicas',         COUNT(*) FROM pessoas_fisicas
UNION ALL SELECT 'pessoas_juridicas',       COUNT(*) FROM pessoas_juridicas
UNION ALL SELECT 'pedidos',                 COUNT(*) FROM pedidos
UNION ALL SELECT 'transacoes_financeiras',  COUNT(*) FROM transacoes_financeiras
UNION ALL SELECT 'fornecedores',            COUNT(*) FROM fornecedores
UNION ALL SELECT 'contatos_fornecedor',     COUNT(*) FROM contatos_fornecedor
UNION ALL SELECT 'produtos',                COUNT(*) FROM produtos
UNION ALL SELECT 'historico_precos',        COUNT(*) FROM historico_precos
UNION ALL SELECT 'depositos',               COUNT(*) FROM depositos
UNION ALL SELECT 'fornece',                 COUNT(*) FROM fornece
UNION ALL SELECT 'contem',                  COUNT(*) FROM contem
UNION ALL SELECT 'armazena',                COUNT(*) FROM armazena;

-- 2. Integridade: cada consulta seguinte deve retornar zero linhas.
-- 2a. Localiza pedidos cujo total difere da soma dos itens.
SELECT p.cod_pedido FROM pedidos p
 WHERE p.valor_total <> (SELECT COALESCE(SUM(qtd_adquirida*pr_unitario),0)
                           FROM contem c WHERE c.cod_pedido = p.cod_pedido);
                           
-- 2b. Confere que cada cliente pertence a exatamente um subtipo.
SELECT c.cod_cliente FROM clientes c
 WHERE (SELECT COUNT(*) FROM pessoas_fisicas  f WHERE f.cod_cliente = c.cod_cliente)
     + (SELECT COUNT(*) FROM pessoas_juridicas j WHERE j.cod_cliente = c.cod_cliente) <> 1;
     
-- 2c. Localiza custos iguais ou superiores ao preço de venda atual.
SELECT f.cod_fornecedor, f.cod_produto FROM fornece f
 WHERE f.preco_custo >= (SELECT valor_venda FROM historico_precos h
                          WHERE h.cod_produto = f.cod_produto
                            AND h.data_vigencia <= CURRENT_DATE
                          ORDER BY data_vigencia DESC LIMIT 1);
    
-- 2d. Localiza pedidos sem itens.
SELECT p.cod_pedido FROM pedidos p
 WHERE NOT EXISTS (SELECT 1 FROM contem c WHERE c.cod_pedido = p.cod_pedido);

-- 2e. Localiza produtos sem preço de venda vigente.
SELECT pr.cod_produto FROM produtos pr
 WHERE NOT EXISTS (SELECT 1 FROM historico_precos h
                    WHERE h.cod_produto = pr.cod_produto
                      AND h.data_vigencia <= CURRENT_DATE);

-- 2f. Localiza produtos sem fornecedor (ficariam fora das views de lucro).
SELECT pr.cod_produto FROM produtos pr
 WHERE NOT EXISTS (SELECT 1 FROM fornece f WHERE f.cod_produto = pr.cod_produto);

-- 2g. Localiza pagamentos aprovados cujo valor difere do total do pedido.
SELECT p.cod_pedido, t.num_transacao
  FROM pedidos p
  JOIN transacoes_financeiras t ON t.cod_pedido = p.cod_pedido
 WHERE t.situacao_pagamento = 'APROVADO'
   AND t.valor <> p.valor_total;