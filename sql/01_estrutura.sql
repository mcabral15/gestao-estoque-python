-- 01_estrutura.sql
-- Banco do sistema de gestão de estoque da Café Lumen, uma cafeteria fictícia.
--
-- Mesma ideia do meu projeto controle-estoque-sql: o saldo não fica guardado.
-- Cada evento que mexe no estoque vira uma linha em movimentacao, e o saldo é a soma
-- de quantidade * sinal. A diferença é que aqui quem grava os dados é um programa
-- em Python, que valida as regras antes de gravar.

DROP DATABASE IF EXISTS estoque_cafe;
CREATE DATABASE estoque_cafe CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE estoque_cafe;

CREATE TABLE produto (
    id_produto      INT          NOT NULL AUTO_INCREMENT,
    sku             VARCHAR(20)  NOT NULL,
    nome            VARCHAR(100) NOT NULL,
    categoria       VARCHAR(30)  NOT NULL,
    unidade         VARCHAR(10)  NOT NULL,
    estoque_minimo  INT          NOT NULL DEFAULT 0,
    ativo           BOOLEAN      NOT NULL DEFAULT TRUE,
    PRIMARY KEY (id_produto),
    UNIQUE KEY uk_produto_sku (sku),
    CHECK (estoque_minimo >= 0)
);

-- codigo é o que a pessoa digita no sistema (ENT, VEN, PER...).
-- sinal: +1 soma no estoque, -1 tira.
CREATE TABLE tipo_movimentacao (
    id_tipo    INT          NOT NULL AUTO_INCREMENT,
    codigo     VARCHAR(10)  NOT NULL,
    nome       VARCHAR(50)  NOT NULL,
    sinal      TINYINT      NOT NULL,
    descricao  VARCHAR(150) NULL,
    PRIMARY KEY (id_tipo),
    UNIQUE KEY uk_tipo_codigo (codigo),
    CHECK (sinal IN (1, -1))
);

-- usuario guarda quem registrou, para dar para investigar depois.
CREATE TABLE movimentacao (
    id_movimentacao  INT          NOT NULL AUTO_INCREMENT,
    id_produto       INT          NOT NULL,
    id_tipo          INT          NOT NULL,
    quantidade       INT          NOT NULL,
    data_hora        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    documento        VARCHAR(30)  NULL,
    observacao       VARCHAR(200) NULL,
    usuario          VARCHAR(50)  NOT NULL,
    PRIMARY KEY (id_movimentacao),
    CONSTRAINT fk_mov_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CONSTRAINT fk_mov_tipo    FOREIGN KEY (id_tipo)    REFERENCES tipo_movimentacao (id_tipo),
    CHECK (quantidade > 0)
);

CREATE INDEX idx_mov_produto_data ON movimentacao (id_produto, data_hora);

-- Contagem física do inventário. Uma contagem por produto por dia.
CREATE TABLE contagem (
    id_contagem         INT         NOT NULL AUTO_INCREMENT,
    id_produto          INT         NOT NULL,
    data_contagem       DATE        NOT NULL,
    quantidade_contada  INT         NOT NULL,
    usuario             VARCHAR(50) NOT NULL,
    PRIMARY KEY (id_contagem),
    UNIQUE KEY uk_contagem (id_produto, data_contagem),
    CONSTRAINT fk_contagem_produto FOREIGN KEY (id_produto) REFERENCES produto (id_produto),
    CHECK (quantidade_contada >= 0)
);

-- View com o saldo atual de cada produto. O programa consulta essa view em vez de
-- repetir a soma em todo lugar.
CREATE VIEW vw_saldo AS
SELECT p.id_produto, p.sku, p.nome, p.categoria, p.unidade, p.estoque_minimo,
       COALESCE(SUM(m.quantidade * t.sinal), 0) AS saldo
FROM produto p
LEFT JOIN movimentacao m      ON m.id_produto = p.id_produto
LEFT JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
WHERE p.ativo = TRUE
GROUP BY p.id_produto, p.sku, p.nome, p.categoria, p.unidade, p.estoque_minimo;
