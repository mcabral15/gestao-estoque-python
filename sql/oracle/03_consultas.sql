-- 03_consultas.sql (versão Oracle)
-- As consultas que o programa faz no MySQL, escritas para o Oracle.
-- O que mais muda é o tratamento de data:
--   DATE(m.data_hora)            -> TRUNC(m.data_hora)
--   '2026-11-28'                 -> DATE '2026-11-28'
--   DATE_FORMAT(data, '%Y-%m')   -> TO_CHAR(data, 'YYYY-MM')
--   LIMIT 20                     -> FETCH FIRST 20 ROWS ONLY
-- No Oracle também não dá para usar o apelido da coluna no HAVING, então a conta é repetida.

-- 1. Produtos abaixo do estoque mínimo
SELECT sku, nome, estoque_minimo, saldo, estoque_minimo - saldo AS repor
FROM vw_saldo
WHERE saldo < estoque_minimo
ORDER BY repor DESC, sku;

-- 2. Perdas e degustações por produto no período
SELECT p.sku, p.nome,
       SUM(CASE WHEN t.codigo = 'PER' THEN m.quantidade ELSE 0 END) AS perdas,
       SUM(CASE WHEN t.codigo IN ('DGC', 'DGE') THEN m.quantidade ELSE 0 END) AS degustado,
       SUM(CASE WHEN t.codigo = 'RTD' THEN m.quantidade ELSE 0 END) AS retornado,
       SUM(CASE WHEN t.codigo IN ('DGC', 'DGE') THEN m.quantidade ELSE 0 END)
     - SUM(CASE WHEN t.codigo = 'RTD' THEN m.quantidade ELSE 0 END) AS degustacao_liquida
FROM movimentacao m
JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
JOIN produto p           ON p.id_produto = m.id_produto
WHERE t.codigo IN ('PER', 'DGC', 'DGE', 'RTD')
  AND TRUNC(m.data_hora) BETWEEN DATE '2026-09-01' AND DATE '2026-11-30'
GROUP BY p.sku, p.nome
ORDER BY perdas DESC, degustacao_liquida DESC, p.sku;

-- 3. Perdas e degustação líquida por mês (o mesmo número do painel do Power BI)
SELECT TO_CHAR(m.data_hora, 'YYYY-MM') AS mes,
       SUM(CASE WHEN t.codigo = 'PER' THEN m.quantidade ELSE 0 END) AS perdas,
       SUM(CASE WHEN t.codigo IN ('DGC', 'DGE') THEN m.quantidade ELSE 0 END)
     - SUM(CASE WHEN t.codigo = 'RTD' THEN m.quantidade ELSE 0 END) AS degustacao_liquida
FROM movimentacao m
JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
GROUP BY TO_CHAR(m.data_hora, 'YYYY-MM')
ORDER BY mes;

-- 4. Divergências da contagem de 28/11/2026
SELECT p.sku, p.nome, p.categoria,
       COALESCE(SUM(m.quantidade * t.sinal), 0) AS saldo_sistema,
       c.quantidade_contada,
       c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) AS diferenca
FROM contagem c
JOIN produto p                ON p.id_produto = c.id_produto
LEFT JOIN movimentacao m      ON m.id_produto = c.id_produto
                             AND TRUNC(m.data_hora) <= c.data_contagem
LEFT JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
WHERE c.data_contagem = DATE '2026-11-28'
GROUP BY p.sku, p.nome, p.categoria, c.quantidade_contada
HAVING c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) <> 0
ORDER BY ABS(c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0)) DESC, p.sku;

-- 5. Últimas 20 movimentações de um produto
SELECT m.id_movimentacao, m.data_hora, t.codigo, t.nome AS tipo,
       m.quantidade * t.sinal AS quantidade, m.documento, m.observacao, m.usuario
FROM movimentacao m
JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
JOIN produto p           ON p.id_produto = m.id_produto
WHERE p.sku = 'CAP-007'
ORDER BY m.data_hora DESC, m.id_movimentacao DESC
FETCH FIRST 20 ROWS ONLY;
