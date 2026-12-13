"""Contagem física e investigação de divergências."""

from datetime import date

from .erros import ErroEstoque
from .produtos import buscar_por_sku


def registrar_contagem(conexao, sku, quantidade_contada, usuario, data_contagem=None):
    """Grava quanto foi contado de um produto no dia."""
    data_contagem = data_contagem or date.today()
    if not isinstance(quantidade_contada, int) or quantidade_contada < 0:
        raise ErroEstoque("A quantidade contada precisa ser um número inteiro, zero ou maior.")

    produto = buscar_por_sku(conexao, sku)
    if produto is None:
        raise ErroEstoque(f"Produto {sku} não encontrado.")

    cursor = conexao.cursor()
    # Se o produto já foi contado no dia, a nova contagem substitui a anterior.
    cursor.execute(
        "INSERT INTO contagem (id_produto, data_contagem, quantidade_contada, usuario) "
        "VALUES (%s, %s, %s, %s) "
        "ON DUPLICATE KEY UPDATE quantidade_contada = VALUES(quantidade_contada), usuario = VALUES(usuario)",
        (produto["id_produto"], data_contagem, quantidade_contada, usuario),
    )
    conexao.commit()


def divergencias(conexao, data_contagem):
    """Compara a contagem do dia com o saldo do sistema no fim daquele dia.

    Diferença positiva é sobra (achou mais do que o sistema diz), negativa é falta.
    Só voltam os produtos em que a contagem não bateu.
    """
    cursor = conexao.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT p.sku, p.nome, p.categoria,
               COALESCE(SUM(m.quantidade * t.sinal), 0) AS saldo_sistema,
               c.quantidade_contada,
               c.quantidade_contada - COALESCE(SUM(m.quantidade * t.sinal), 0) AS diferenca
        FROM contagem c
        JOIN produto p                ON p.id_produto = c.id_produto
        LEFT JOIN movimentacao m      ON m.id_produto = c.id_produto
                                     AND DATE(m.data_hora) <= c.data_contagem
        LEFT JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo
        WHERE c.data_contagem = %s
        GROUP BY p.sku, p.nome, p.categoria, c.quantidade_contada
        HAVING diferenca <> 0
        ORDER BY ABS(diferenca) DESC, p.sku
        """,
        (data_contagem,),
    )
    return cursor.fetchall()


def possiveis_inversoes(conexao, data_contagem):
    """Procura pares de produtos da mesma categoria em que a sobra de um é igual
    à falta do outro. É o sinal típico de um produto registrado no lugar do outro.
    Não prova nada, só mostra por onde começar a conferência.
    """
    lista = divergencias(conexao, data_contagem)
    sobras = [d for d in lista if d["diferenca"] > 0]
    faltas = [d for d in lista if d["diferenca"] < 0]

    pares = []
    for sobra in sobras:
        for falta in faltas:
            if sobra["categoria"] == falta["categoria"] and sobra["diferenca"] == -falta["diferenca"]:
                pares.append({
                    "sku_sobra": sobra["sku"], "produto_sobra": sobra["nome"],
                    "sku_falta": falta["sku"], "produto_falta": falta["nome"],
                    "quantidade": sobra["diferenca"],
                })
    return pares
