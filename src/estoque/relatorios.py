"""Relatórios do estoque e exportação para CSV."""

import csv
from pathlib import Path


def abaixo_do_minimo(conexao):
    """Produtos com saldo menor que o estoque mínimo, com quanto falta repor."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute(
        "SELECT sku, nome, estoque_minimo, saldo, estoque_minimo - saldo AS repor "
        "FROM vw_saldo WHERE saldo < estoque_minimo ORDER BY repor DESC, sku"
    )
    return cursor.fetchall()


def resumo_por_tipo(conexao, inicio, fim):
    """Quantas unidades passaram por cada tipo de movimentação no período."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute(
        "SELECT t.codigo, t.nome, COUNT(m.id_movimentacao) AS registros, "
        "       COALESCE(SUM(m.quantidade), 0) AS unidades "
        "FROM tipo_movimentacao t "
        "LEFT JOIN movimentacao m ON m.id_tipo = t.id_tipo AND DATE(m.data_hora) BETWEEN %s AND %s "
        "GROUP BY t.id_tipo, t.codigo, t.nome ORDER BY t.id_tipo",
        (inicio, fim),
    )
    return cursor.fetchall()


def perdas_e_degustacoes(conexao, inicio, fim):
    """Perdas, degustações e retornos por produto no período.

    A degustação líquida desconta o que voltou para venda.
    """
    cursor = conexao.cursor(dictionary=True)
    cursor.execute(
        """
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
          AND DATE(m.data_hora) BETWEEN %s AND %s
        GROUP BY p.sku, p.nome
        ORDER BY perdas DESC, degustacao_liquida DESC, p.sku
        """,
        (inicio, fim),
    )
    return cursor.fetchall()


def exportar_csv(linhas, caminho):
    """Salva uma lista de dicionários em CSV, separado por ponto e vírgula para
    abrir direto no Excel em português."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if not linhas:
        caminho.write_text("", encoding="utf-8-sig")
        return caminho
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0].keys()), delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)
    return caminho
