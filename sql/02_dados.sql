-- 02_dados.sql
-- Tipos de movimentação e cadastro inicial da Café Lumen. Tudo fictício.
-- As movimentações não ficam aqui: elas são registradas pelo programa
-- (ou pelo script de demonstração em docs/).

USE estoque_cafe;

INSERT INTO tipo_movimentacao (codigo, nome, sinal, descricao) VALUES
('ENT', 'Entrada',                 1, 'Mercadoria recebida do centro de distribuição'),
('VEN', 'Venda',                  -1, 'Venda para cliente'),
('TRE', 'Troca (entrada)',         1, 'Produto devolvido pelo cliente na troca'),
('TRS', 'Troca (saída)',          -1, 'Produto novo entregue ao cliente na troca'),
('TRF', 'Transferência',          -1, 'Envio para outra loja'),
('PER', 'Perda',                  -1, 'Avaria, quebra ou validade vencida'),
('DGC', 'Degustação de cliente',  -1, 'Produto usado para degustação de cliente'),
('DGE', 'Degustação de equipe',   -1, 'Produto usado pela equipe'),
('RTD', 'Retorno de degustação',   1, 'Sobra de degustação que voltou para venda'),
('AJP', 'Ajuste positivo',         1, 'Correção para mais depois de conferência'),
('AJN', 'Ajuste negativo',        -1, 'Correção para menos depois de conferência');

INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES
('CAP-001', 'Cápsula Lumen Origem Brasil',     'Cápsula',   'caixa', 30),
('CAP-002', 'Cápsula Lumen Origem Colômbia',   'Cápsula',   'caixa', 25),
('CAP-003', 'Cápsula Lumen Origem Etiópia',    'Cápsula',   'caixa', 20),
('CAP-004', 'Cápsula Lumen Intenso 10',        'Cápsula',   'caixa', 35),
('CAP-005', 'Cápsula Lumen Intenso 12',        'Cápsula',   'caixa', 20),
('CAP-006', 'Cápsula Lumen Descafeinado',      'Cápsula',   'caixa', 15),
('CAP-007', 'Cápsula Lumen Baunilha',          'Cápsula',   'caixa', 15),
('CAP-008', 'Cápsula Lumen Caramelo',          'Cápsula',   'caixa', 15),
('ACE-001', 'Xícara de Espresso 80ml',         'Acessório', 'un',     6),
('ACE-002', 'Xícara de Lungo 150ml',           'Acessório', 'un',     6),
('ACE-003', 'Copo Térmico 300ml',              'Acessório', 'un',     5),
('ACE-004', 'Descalcificante',                 'Acessório', 'un',     8),
('ACE-005', 'Porta-cápsulas',                  'Acessório', 'un',     3),
('MAQ-001', 'Máquina Lumen Compacta',          'Máquina',   'un',     2),
('MAQ-002', 'Máquina Lumen com Vaporizador',   'Máquina',   'un',     1);
