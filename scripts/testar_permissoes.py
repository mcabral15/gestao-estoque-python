"""Testa o que cada usuário do MySQL consegue fazer no sistema.

Roda as mesmas funções do programa conectando com cada usuário criado no
sql/03_usuarios.sql e mostra se a ação passou ou foi negada pelo banco.

Para rodar, na pasta do projeto, depois do carregar_demo.py e do 03_usuarios.sql:
    python scripts/testar_permissoes.py
"""

import os
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from mysql.connector import Error as ErroMySQL  # noqa: E402

from estoque import inventario, movimentacoes, produtos  # noqa: E402
from estoque.conexao import conectar  # noqa: E402

USUARIOS = {
    "consulta_loja": "Consulta#2026",
    "operador_estoque": "Operador#2026",
    "gerente_estoque": "Gerente#2026",
}

# Cada ação é testada dentro de uma transação que é desfeita no fim,
# para o teste não deixar nada gravado no banco.
ACOES = [
    ("listar produtos", lambda c: produtos.listar(c)),
    ("registrar venda", lambda c: movimentacoes._validar_e_inserir(
        c.cursor(dictionary=True), "CAP-001", "VEN", 1, "teste", None, None, date(2026, 11, 30))),
    ("registrar contagem", lambda c: c.cursor().execute(
        "INSERT INTO contagem (id_produto, data_contagem, quantidade_contada, usuario) VALUES (1, '2026-11-30', 10, 'teste') "
        "ON DUPLICATE KEY UPDATE quantidade_contada = VALUES(quantidade_contada)")),
    ("cadastrar produto", lambda c: c.cursor().execute(
        "INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) VALUES ('TST-001', 'Teste', 'Acessório', 'un', 0)")),
    ("apagar movimentação", lambda c: c.cursor().execute("DELETE FROM movimentacao WHERE id_movimentacao = 1")),
    ("alterar movimentação", lambda c: c.cursor().execute("UPDATE movimentacao SET quantidade = 1 WHERE id_movimentacao = 1")),
]


def main():
    print(f"{'ação':<22}" + "".join(f"{u:<18}" for u in USUARIOS))
    resultados = {}
    for usuario, senha in USUARIOS.items():
        os.environ["ESTOQUE_USUARIO"] = usuario
        os.environ["ESTOQUE_SENHA"] = senha
        conexao = conectar()
        for nome, acao in ACOES:
            try:
                acao(conexao)
                resultados[(nome, usuario)] = "permitido"
            except ErroMySQL as erro:
                resultados[(nome, usuario)] = f"negado ({erro.errno})"
            finally:
                conexao.rollback()
        conexao.close()
    for nome, _ in ACOES:
        print(f"{nome:<22}" + "".join(f"{resultados[(nome, u)]:<18}" for u in USUARIOS))


if __name__ == "__main__":
    main()
