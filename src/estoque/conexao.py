"""Conexão com o banco MySQL.

Os dados de acesso vêm de variáveis de ambiente, para a senha não ficar escrita
no código. Se a variável não existir, uso um valor padrão de teste local.
"""

import os

import mysql.connector


def conectar():
    """Abre e devolve uma conexão com o banco do estoque."""
    return mysql.connector.connect(
        host=os.getenv("ESTOQUE_HOST", "127.0.0.1"),
        port=int(os.getenv("ESTOQUE_PORTA", "3306")),
        user=os.getenv("ESTOQUE_USUARIO", "root"),
        password=os.getenv("ESTOQUE_SENHA", ""),
        database=os.getenv("ESTOQUE_BANCO", "estoque_cafe"),
        autocommit=False,  # eu decido quando confirmar (commit) ou desfazer (rollback)
    )
