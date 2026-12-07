-- =====================================================================
-- Bem Fluído | Etapa 5: views e consultas
-- Pré-requisito: executar as 4 etapas anteriores e conectar-se ao banco Bem_Fluido.
-- Execução: como superusuário, pelo Query Tool do banco Bem_Fluido.
-- Ação: recria cinco views e executa as consultas C1 a C8.
-- =====================================================================

SET SEARCH_PATH TO bem_fluido;

-- Remove as views anteriores em ordem inversa de dependência.
DROP VIEW IF EXISTS vw_lucro_pedidos CASCADE;
DROP VIEW IF EXISTS vw_lucro_itens CASCADE;
DROP VIEW IF EXISTS vw_painel_pedidos CASCADE;
DROP VIEW IF EXISTS vw_estoque_atual CASCADE;
DROP VIEW IF EXISTS vw_preco_vigente CASCADE;

-- ---------------------------------------------------------------------
-- VIEWS DE APOIO
-- ---------------------------------------------------------------------
CREATE VIEW vw_painel_pedidos AS
SELECT p.cod_pedido, p.data_solicitacao, c.cod_cliente,
       CASE WHEN pf.cod_cliente IS NOT NULL THEN 'PF'
            WHEN pj.cod_cliente IS NOT NULL THEN 'PJ' END AS tipo_cliente,
       COALESCE(it.qtd_itens, 0) AS qtd_itens,
       COALESCE(it.qtd_unidades, 0) AS qtd_unidades,
       p.valor_total, p.status_logistico,
       COALESCE(ut.forma_pagamento, 'NÃO INFORMADO') AS forma_pagamento,
       COALESCE(ut.situacao_pagamento, 'SEM TENTATIVA') AS status_pagamento
FROM pedidos p
JOIN clientes c ON c.cod_cliente = p.cod_cliente
LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
LEFT JOIN (
    SELECT cod_pedido, COUNT(*) AS qtd_itens,
           SUM(qtd_adquirida) AS qtd_unidades
    FROM contem GROUP BY cod_pedido
) it ON it.cod_pedido = p.cod_pedido
LEFT JOIN transacoes_financeiras ut
    ON ut.num_transacao = (
    SELECT tf.num_transacao
    FROM transacoes_financeiras tf
    WHERE tf.cod_pedido = p.cod_pedido
    ORDER BY tf.data_transacao DESC, tf.num_transacao DESC
    LIMIT 1
);

CREATE VIEW vw_lucro_itens AS
SELECT ct.cod_pedido, ct.cod_produto, pr.categoria,
       ct.qtd_adquirida, ct.pr_unitario,
       ROUND(cm.custo_medio, 2) AS custo_unitario,
       ct.qtd_adquirida * ct.pr_unitario AS receita_item,
       ROUND(ct.qtd_adquirida * cm.custo_medio, 2) AS custo_item,
       ROUND(ct.qtd_adquirida * (ct.pr_unitario - cm.custo_medio), 2) AS lucro_item
FROM contem ct
JOIN produtos pr ON pr.cod_produto = ct.cod_produto
JOIN (
    SELECT cod_produto, AVG(preco_custo) AS custo_medio
    FROM fornece GROUP BY cod_produto
) cm ON cm.cod_produto = ct.cod_produto;

CREATE VIEW vw_lucro_pedidos AS
SELECT cod_pedido,
       SUM(receita_item) AS receita,
       SUM(custo_item) AS custo,
       SUM(lucro_item) AS lucro,
       ROUND(100 * SUM(lucro_item) / SUM(receita_item), 1) AS margem_pct,
       ROUND(100 * SUM(lucro_item) / SUM(custo_item), 1) AS retorno_pct
FROM vw_lucro_itens
GROUP BY cod_pedido;

-- Estoque mais recente de cada produto em cada depósito.
CREATE VIEW vw_estoque_atual AS
SELECT a.cod_produto, pr.nome AS produto,
       a.cod_deposito, d.nome AS deposito,
       a.qtd_estoque, a.data_hora_registro
FROM armazena a
JOIN produtos pr ON pr.cod_produto = a.cod_produto
JOIN depositos d ON d.cod_deposito = a.cod_deposito
WHERE a.data_hora_registro = (
    SELECT MAX(a2.data_hora_registro)
    FROM armazena a2
    WHERE a2.cod_produto = a.cod_produto
      AND a2.cod_deposito = a.cod_deposito);

-- Preço de venda vigente hoje para cada produto.
CREATE VIEW vw_preco_vigente AS
SELECT pr.cod_produto, pr.nome AS produto, pr.categoria,
       hp.valor_venda, hp.data_vigencia
FROM produtos pr
JOIN historico_precos hp ON hp.cod_produto = pr.cod_produto
WHERE hp.data_vigencia = (
    SELECT MAX(h2.data_vigencia)
    FROM historico_precos h2
    WHERE h2.cod_produto = pr.cod_produto
      AND h2.data_vigencia <= CURRENT_DATE);

-- ---------------------------------------------------------------------
-- CONSULTAS
-- ---------------------------------------------------------------------
-- C1. Resume faturamento por tipo de cliente e forma de pagamento.
SELECT tipo_cliente, forma_pagamento, COUNT(*) AS qtd_pedidos,
       SUM(valor_total) AS faturamento,
       ROUND(AVG(valor_total), 2) AS ticket_medio
FROM vw_painel_pedidos
WHERE status_pagamento = 'APROVADO'
  AND status_logistico <> 'CANCELADO'
GROUP BY tipo_cliente, forma_pagamento
HAVING COUNT(*) >= 2
ORDER BY faturamento DESC;

-- C2. Lista clientes sem pagamentos aprovados.
SELECT c.cod_cliente,
       COALESCE(pf.nome, pj.razao_social) AS nome,
       c.email
FROM clientes c
LEFT JOIN pessoas_fisicas pf ON pf.cod_cliente = c.cod_cliente
LEFT JOIN pessoas_juridicas pj ON pj.cod_cliente = c.cod_cliente
WHERE NOT EXISTS (
    SELECT 1 FROM pedidos p
    JOIN transacoes_financeiras t ON t.cod_pedido = p.cod_pedido
    WHERE p.cod_cliente = c.cod_cliente
      AND t.situacao_pagamento = 'APROVADO'
);

-- C3. Lista produtos com preço atual acima dos custos dos fornecedores.
SELECT pr.cod_produto, pr.nome, hp.valor_venda
FROM produtos pr
JOIN historico_precos hp ON hp.cod_produto = pr.cod_produto
WHERE hp.data_vigencia = (
    SELECT MAX(h2.data_vigencia)
    FROM historico_precos h2
    WHERE h2.cod_produto = pr.cod_produto
      AND h2.data_vigencia <= CURRENT_DATE)
  AND EXISTS (SELECT 1 FROM fornece f WHERE f.cod_produto = pr.cod_produto)
  AND hp.valor_venda > ALL (
      SELECT f.preco_custo FROM fornece f
      WHERE f.cod_produto = pr.cod_produto);

-- C4. Compara o custo de cada fornecedor com os demais para o produto.
SELECT fo.razao_social AS fornecedor, pr.nome AS produto, f.preco_custo
FROM fornece f
JOIN fornecedores fo ON fo.cod_fornecedor = f.cod_fornecedor
JOIN produtos pr ON pr.cod_produto = f.cod_produto
WHERE f.preco_custo > SOME (
    SELECT f2.preco_custo FROM fornece f2
    WHERE f2.cod_produto = f.cod_produto
      AND f2.cod_fornecedor <> f.cod_fornecedor)
ORDER BY pr.nome, f.preco_custo DESC;

-- C5. Lista produtos adquiridos por clientes pessoa jurídica.
SELECT pr.cod_produto, pr.nome, pr.categoria
FROM produtos pr
WHERE pr.cod_produto IN (
    SELECT ct.cod_produto
    FROM contem ct
    JOIN pedidos p ON p.cod_pedido = ct.cod_pedido
    JOIN pessoas_juridicas pj ON pj.cod_cliente = p.cod_cliente);

-- C6. Resume unidades, receita e margem por categoria.
SELECT li.categoria,
       SUM(li.qtd_adquirida) AS unidades,
       SUM(li.receita_item) AS receita,
       SUM(li.lucro_item) AS lucro,
       ROUND(100 * SUM(li.lucro_item) / SUM(li.receita_item), 1) AS margem_pct
FROM vw_lucro_itens li
JOIN pedidos p ON p.cod_pedido = li.cod_pedido
WHERE p.status_logistico <> 'CANCELADO'
GROUP BY li.categoria
HAVING SUM(li.lucro_item) > 0
ORDER BY lucro DESC;

-- C7. Lista pedidos com margem abaixo da margem global dos não cancelados.
SELECT lp.cod_pedido, p.cod_cliente, lp.receita, lp.lucro, lp.margem_pct
FROM vw_lucro_pedidos lp
JOIN pedidos p ON p.cod_pedido = lp.cod_pedido
WHERE p.status_logistico <> 'CANCELADO'
  AND lp.margem_pct < (
      SELECT ROUND(100 * SUM(lp2.lucro) / SUM(lp2.receita), 1)
      FROM vw_lucro_pedidos lp2
      JOIN pedidos p2 ON p2.cod_pedido = lp2.cod_pedido
      WHERE p2.status_logistico <> 'CANCELADO')
ORDER BY lp.margem_pct;

-- C8. Lista produtos com estoque total inferior a dez unidades.
SELECT pr.cod_produto, pr.nome,
       COALESCE(SUM(a.qtd_estoque), 0) AS estoque_total
FROM produtos pr
LEFT JOIN armazena a
       ON a.cod_produto = pr.cod_produto
      AND a.data_hora_registro = (
          SELECT MAX(a2.data_hora_registro)
          FROM armazena a2
          WHERE a2.cod_produto = a.cod_produto
            AND a2.cod_deposito = a.cod_deposito)
GROUP BY pr.cod_produto, pr.nome
HAVING COALESCE(SUM(a.qtd_estoque), 0) < 10
ORDER BY estoque_total;