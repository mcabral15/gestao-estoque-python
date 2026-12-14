-- 02_dados.sql (versão Oracle)
-- Os mesmos tipos e produtos do sql/02_dados.sql. Aqui cada linha tem o seu INSERT,
-- porque o INSERT com várias linhas no VALUES só existe no Oracle a partir da versão 23.

INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('ENT', 'Entrada',                 1, 'Mercadoria recebida do centro de distribuição');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('VEN', 'Venda',                  -1, 'Venda para cliente');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('TRE', 'Troca (entrada)',         1, 'Produto devolvido pelo cliente na troca');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('TRS', 'Troca (saída)',          -1, 'Produto novo entregue ao cliente na troca');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('TRF', 'Transferência',          -1, 'Envio para outra loja');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('PER', 'Perda',                  -1, 'Avaria, quebra ou validade vencida');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('DGC', 'Degustação de cliente',  -1, 'Produto usado para degustação de cliente');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('DGE', 'Degustação de equipe',   -1, 'Produto usado pela equipe');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('RTD', 'Retorno de degustação',   1, 'Sobra de degustação que voltou para venda');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('AJP', 'Ajuste positivo',         1, 'Correção para mais depois de conferência');
INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES ('AJN', 'Ajuste negativo',        -1, 'Correção para menos depois de conferência');

INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-001', 'Cápsula Lumen Origem Brasil',     'Cápsula',   'caixa', 30);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-002', 'Cápsula Lumen Origem Colômbia',   'Cápsula',   'caixa', 25);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-003', 'Cápsula Lumen Origem Etiópia',    'Cápsula',   'caixa', 20);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-004', 'Cápsula Lumen Intenso 10',        'Cápsula',   'caixa', 35);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-005', 'Cápsula Lumen Intenso 12',        'Cápsula',   'caixa', 20);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-006', 'Cápsula Lumen Descafeinado',      'Cápsula',   'caixa', 15);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-007', 'Cápsula Lumen Baunilha',          'Cápsula',   'caixa', 15);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('CAP-008', 'Cápsula Lumen Caramelo',          'Cápsula',   'caixa', 15);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('ACE-001', 'Xícara de Espresso 80ml',         'Acessório', 'un',     6);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('ACE-002', 'Xícara de Lungo 150ml',           'Acessório', 'un',     6);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('ACE-003', 'Copo Térmico 300ml',              'Acessório', 'un',     5);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('ACE-004', 'Descalcificante',                 'Acessório', 'un',     8);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('ACE-005', 'Porta-cápsulas',                  'Acessório', 'un',     3);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('MAQ-001', 'Máquina Lumen Compacta',          'Máquina',   'un',     2);
INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('MAQ-002', 'Máquina Lumen com Vaporizador',   'Máquina',   'un',     1);

COMMIT;
