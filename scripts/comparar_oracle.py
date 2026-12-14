"""Copia os dados do MySQL para o Oracle e confere se as consultas dão o mesmo resultado.

Serve para testar se a estrutura funciona igual nos dois bancos. Antes de rodar:
  1. carregar_demo.py no MySQL;
  2. sql/oracle/00_usuario.sql como SYSTEM e depois 01_estrutura.sql como estoque_cafe
     (os tipos e produtos vêm do MySQL, então o 02_dados.sql do Oracle não precisa rodar aqui).

Para rodar, na pasta do projeto:
    pip install oracledb
    python scripts/comparar_oracle.py

O Oracle é acessado com a biblioteca oracledb, que não precisa instalar o cliente do Oracle.
Os dados de acesso vêm de variáveis de ambiente, com o padrão de um banco de teste local.
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import oracledb  # noqa: E402

from estoque.conexao import conectar  # noqa: E402

TABELAS = {
    "tipo_movimentacao": ["id_tipo", "codigo", "nome", "sinal", "descricao"],
    "produto": ["id_produto", "sku", "nome", "categoria", "unidade", "estoque_minimo", "ativo"],
    "movimentacao": ["id_movimentacao", "id_produto", "id_tipo", "quantidade", "data_hora",
                     "documento", "observacao", "usuario"],
    "contagem": ["id_contagem", "id_produto", "data_contagem", "quantidade_contada", "usuario"],
}

# As mesmas perguntas escritas nos dois dialetos. A diferença é quase toda no tratamento de data.
CONSULTAS = {
    "saldo de cada produto": (
        "SELECT sku, saldo FROM vw_saldo ORDER BY sku",
        "SELECT sku, saldo FROM vw_saldo ORDER BY sku",
    ),
    "perdas e degustação por mês": (
        "SELECT DATE_FORMAT(m.data_hora, '%Y-%m') AS mes, "
        "SUM(CASE WHEN t.codigo = 'PER' THEN m.quantidade ELSE 0 END), "
        "SUM(CASE WHEN t.codigo IN ('DGC','DGE') THEN m.quantidade ELSE 0 END) "
        "- SUM(CASE WHEN t.codigo = 'RTD' THEN m.quantidade ELSE 0 END) "
        "FROM movimentacao m JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo GROUP BY mes ORDER BY mes",
        "SELECT TO_CHAR(m.data_hora, 'YYYY-MM') AS mes, "
        "SUM(CASE WHEN t.codigo = 'PER' THEN m.quantidade ELSE 0 END), "
        "SUM(CASE WHEN t.codigo IN ('DGC','DGE') THEN m.quantidade ELSE 0 END) "
        "- SUM(CASE WHEN t.codigo = 'RTD' THEN m.quantidade ELSE 0 END) "
        "FROM movimentacao m JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        "GROUP BY TO_CHAR(m.data_hora, 'YYYY-MM') ORDER BY mes",
    ),
    "divergências de 28/11/2026": (
        "SELECT p.sku, c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) AS dif "
        "FROM contagem c JOIN produto p ON p.id_produto = c.id_produto "
        "LEFT JOIN movimentacao m ON m.id_produto = c.id_produto AND DATE(m.data_hora) <= c.data_contagem "
        "LEFT JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        "WHERE c.data_contagem = '2026-11-28' GROUP BY p.sku, c.quantidade_contada HAVING dif <> 0 ORDER BY p.sku",
        "SELECT p.sku, c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) AS dif "
        "FROM contagem c JOIN produto p ON p.id_produto = c.id_produto "
        "LEFT JOIN movimentacao m ON m.id_produto = c.id_produto AND TRUNC(m.data_hora) <= c.data_contagem "
        "LEFT JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        "WHERE c.data_contagem = DATE '2026-11-28' GROUP BY p.sku, c.quantidade_contada "
        "HAVING c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) <> 0 ORDER BY p.sku",
    ),
}


def conectar_oracle():
    return oracledb.connect(
        user=os.getenv("ORACLE_USUARIO", "estoque_cafe"),
        password=os.getenv("ORACLE_SENHA", "Estoque#2026"),
        dsn=os.getenv("ORACLE_DSN", "localhost:1521/FREEPDB1"),
    )


def copiar(mysql, oracle):
    cur_m = mysql.cursor()
    cur_o = oracle.cursor()
    for tabela in reversed(list(TABELAS)):  # apaga das filhas para as mães, por causa das FKs
        cur_o.execute(f"DELETE FROM {tabela}")
    for tabela, colunas in TABELAS.items():
        cur_m.execute(f"SELECT {', '.join(colunas)} FROM {tabela} ORDER BY 1")
        linhas = [tuple(int(v) if isinstance(v, bool) else v for v in l) for l in cur_m.fetchall()]
        marcadores = ", ".join(f":{i + 1}" for i in range(len(colunas)))
        # Os ids vão junto para as chaves estrangeiras continuarem apontando para as mesmas linhas.
        cur_o.executemany(f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({marcadores})", linhas)
        print(f"  {tabela:<18} {len(linhas):>5} linhas copiadas")
    oracle.commit()


def normalizar(linhas):
    """Deixa os números no mesmo tipo (o MySQL devolve Decimal, o Oracle int)."""
    return [tuple(int(v) if not isinstance(v, str) else v for v in l) for l in linhas]


def main():
    mysql = conectar()
    oracle = conectar_oracle()
    print("Copiando do MySQL para o Oracle:")
    copiar(mysql, oracle)

    print("\nComparando as consultas:")
    for nome, (sql_mysql, sql_oracle) in CONSULTAS.items():
        cur_m = mysql.cursor()
        cur_m.execute(sql_mysql)
        cur_o = oracle.cursor()
        cur_o.execute(sql_oracle)
        a, b = normalizar(cur_m.fetchall()), normalizar(cur_o.fetchall())
        print(f"  {nome:<30} {'igual' if a == b else 'DIFERENTE'} ({len(a)} linhas)")
        if nome == "perdas e degustação por mês":
            for linha in b:
                print(f"      {linha[0]}  perdas {linha[1]:>3}  degustação líquida {linha[2]:>3}")
    mysql.close()
    oracle.close()


if __name__ == "__main__":
    main()
