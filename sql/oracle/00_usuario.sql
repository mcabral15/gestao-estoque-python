-- 00_usuario.sql
-- Cria o usuário (schema) do estoque no Oracle. No Oracle não existe CREATE DATABASE
-- como no MySQL: cada usuário já é um schema, e as tabelas ficam dentro dele.
--
-- Rode conectado como SYSTEM no banco plugável FREEPDB1 (Oracle Database Free), por exemplo:
--   sqlplus system@localhost:1521/FREEPDB1 @00_usuario.sql
-- A senha abaixo é de um banco de teste local.

DROP USER IF EXISTS estoque_cafe CASCADE;

CREATE USER estoque_cafe IDENTIFIED BY "Estoque#2026"
    DEFAULT TABLESPACE users
    QUOTA UNLIMITED ON users;

GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE TO estoque_cafe;
