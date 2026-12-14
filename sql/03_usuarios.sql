-- 03_usuarios.sql
-- Usuários do MySQL com permissões diferentes para cada função na loja.
--
-- Até aqui o programa conectava como root, que pode tudo. Na loja nem todo mundo precisa
-- registrar movimentação, e ninguém precisa apagar uma. Então separei três perfis:
--
--   estoque_consulta -> consulta_loja     só consulta saldo, histórico e relatórios
--   estoque_registro -> operador_estoque  registra movimentações e contagens
--   estoque_gerente  -> gerente_estoque   também cadastra e altera produtos
--
-- Ninguém recebe UPDATE nem DELETE em movimentacao. Movimentação errada não se apaga:
-- se corrige com um ajuste, que precisa de motivo e fica registrado com o usuário.
-- As senhas abaixo são de um banco de teste local, não são senhas reais.
--
-- Rode depois do 01 e do 02, como root.

USE estoque_cafe;

DROP USER IF EXISTS 'consulta_loja'@'localhost', 'operador_estoque'@'localhost', 'gerente_estoque'@'localhost';
DROP ROLE IF EXISTS 'estoque_consulta', 'estoque_registro', 'estoque_gerente';

CREATE ROLE 'estoque_consulta', 'estoque_registro', 'estoque_gerente';

-- Consulta: só leitura, em todas as tabelas e na view de saldo.
GRANT SELECT ON estoque_cafe.* TO 'estoque_consulta';

-- Registro: lê tudo, grava movimentação e grava ou corrige a contagem do dia.
-- O UPDATE na contagem é só nas duas colunas que o ON DUPLICATE KEY UPDATE altera.
-- O LOCK TABLES é exigido pelo MySQL para o SELECT ... FOR UPDATE que trava o produto
-- antes de conferir o saldo. Sem ele, a trava dá erro de permissão.
GRANT SELECT, LOCK TABLES ON estoque_cafe.* TO 'estoque_registro';
GRANT INSERT ON estoque_cafe.movimentacao TO 'estoque_registro';
GRANT INSERT ON estoque_cafe.contagem TO 'estoque_registro';
GRANT UPDATE (quantidade_contada, usuario) ON estoque_cafe.contagem TO 'estoque_registro';

-- Gerente: tudo o que o registro faz, mais cadastrar e alterar produtos.
GRANT 'estoque_registro' TO 'estoque_gerente';
GRANT INSERT, UPDATE ON estoque_cafe.produto TO 'estoque_gerente';

CREATE USER 'consulta_loja'@'localhost'    IDENTIFIED BY 'Consulta#2026';
CREATE USER 'operador_estoque'@'localhost' IDENTIFIED BY 'Operador#2026';
CREATE USER 'gerente_estoque'@'localhost'  IDENTIFIED BY 'Gerente#2026';

GRANT 'estoque_consulta' TO 'consulta_loja'@'localhost';
GRANT 'estoque_registro' TO 'operador_estoque'@'localhost';
GRANT 'estoque_gerente'  TO 'gerente_estoque'@'localhost';

-- Sem isso a role fica concedida mas inativa quando o usuário entra.
SET DEFAULT ROLE ALL TO 'consulta_loja'@'localhost', 'operador_estoque'@'localhost', 'gerente_estoque'@'localhost';

-- Conferência
SHOW GRANTS FOR 'consulta_loja'@'localhost' USING 'estoque_consulta';
SHOW GRANTS FOR 'operador_estoque'@'localhost' USING 'estoque_registro';
SHOW GRANTS FOR 'gerente_estoque'@'localhost' USING 'estoque_gerente';
