"""Funções de apoio dos testes: recriam um banco só para teste a cada execução."""

import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

BANCO_TESTE = "estoque_cafe_teste"
os.environ["ESTOQUE_BANCO"] = BANCO_TESTE

import mysql.connector  # noqa: E402

from estoque.conexao import conectar  # noqa: E402


def _comandos(arquivo):
    """Lê um script .sql e separa os comandos pelo ponto e vírgula."""
    texto = arquivo.read_text(encoding="utf-8")
    texto = re.sub(r"--[^\n]*", "", texto)
    texto = texto.replace("estoque_cafe", BANCO_TESTE)
    return [c.strip() for c in texto.split(";") if c.strip()]


def recriar_banco():
    """Apaga e cria o banco de teste do zero com os scripts da pasta sql."""
    conexao = mysql.connector.connect(
        host=os.getenv("ESTOQUE_HOST", "127.0.0.1"),
        port=int(os.getenv("ESTOQUE_PORTA", "3306")),
        user=os.getenv("ESTOQUE_USUARIO", "root"),
        password=os.getenv("ESTOQUE_SENHA", ""),
    )
    cursor = conexao.cursor()
    for script in ("01_estrutura.sql", "02_dados.sql"):
        for comando in _comandos(RAIZ / "sql" / script):
            cursor.execute(comando)
    conexao.commit()
    conexao.close()
    return conectar()
