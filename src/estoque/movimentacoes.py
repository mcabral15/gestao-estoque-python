"""Registro de movimentações de estoque.

Toda entrada e saída passa por aqui. Antes de gravar, o programa confere as regras:

- a quantidade precisa ser um número inteiro maior que zero;
- o produto e o tipo de movimentação precisam existir;
- uma saída não pode deixar o saldo negativo;
- perda e ajuste precisam de um motivo na observação;
- o retorno de degustação do dia não pode passar do que foi degustado no dia.
"""

from datetime import datetime

from .erros import ErroEstoque

# Tipos que exigem uma explicação de quem registrou.
TIPOS_COM_MOTIVO = ("PER", "AJP", "AJN")


def _buscar_tipo(cursor, codigo):
    cursor.execute("SELECT id_tipo, codigo, nome, sinal FROM tipo_movimentacao WHERE codigo = %s",
                   (codigo.strip().upper(),))
    tipo = cursor.fetchone()
    if tipo is None:
        raise ErroEstoque(f"Tipo de movimentação {codigo} não existe.")
    return tipo


def _travar_produto(cursor, sku):
    """Busca o produto e trava a linha dele até o fim da transação.

    O FOR UPDATE impede que duas pessoas registrem saída do mesmo produto ao mesmo
    tempo e as duas passem na conferência de saldo.
    """
    cursor.execute("SELECT id_produto, sku, nome FROM produto WHERE sku = %s AND ativo = TRUE FOR UPDATE",
                   (sku.strip().upper(),))
    produto = cursor.fetchone()
    if produto is None:
        raise ErroEstoque(f"Produto {sku} não encontrado.")
    return produto


def _saldo(cursor, id_produto):
    cursor.execute(
        "SELECT COALESCE(SUM(m.quantidade * t.sinal), 0) AS saldo "
        "FROM movimentacao m JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        "WHERE m.id_produto = %s",
        (id_produto,),
    )
    return int(cursor.fetchone()["saldo"])


def _quantidade_no_dia(cursor, id_produto, codigos, dia):
    marcadores = ", ".join(["%s"] * len(codigos))
    cursor.execute(
        "SELECT COALESCE(SUM(m.quantidade), 0) AS total "
        "FROM movimentacao m JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        f"WHERE m.id_produto = %s AND t.codigo IN ({marcadores}) AND DATE(m.data_hora) = %s",
        (id_produto, *codigos, dia),
    )
    return int(cursor.fetchone()["total"])


def _validar_e_inserir(cursor, sku, codigo, quantidade, usuario, documento, observacao, data_hora):
    """Confere as regras e grava uma movimentação. Não faz commit."""
    if not isinstance(quantidade, int) or quantidade <= 0:
        raise ErroEstoque("A quantidade precisa ser um número inteiro maior que zero.")

    tipo = _buscar_tipo(cursor, codigo)
    produto = _travar_produto(cursor, sku)

    if tipo["codigo"] in TIPOS_COM_MOTIVO and not (observacao or "").strip():
        raise ErroEstoque(f"{tipo['nome']} precisa de um motivo na observação.")

    if tipo["sinal"] == -1:
        saldo = _saldo(cursor, produto["id_produto"])
        if quantidade > saldo:
            raise ErroEstoque(
                f"Saldo insuficiente de {produto['sku']}: tem {saldo}, tentou tirar {quantidade}."
            )

    if tipo["codigo"] == "RTD":
        dia = data_hora.date()
        degustado = _quantidade_no_dia(cursor, produto["id_produto"], ("DGC", "DGE"), dia)
        retornado = _quantidade_no_dia(cursor, produto["id_produto"], ("RTD",), dia)
        if retornado + quantidade > degustado:
            raise ErroEstoque(
                f"Retorno maior que a degustação do dia: degustado {degustado}, "
                f"já retornado {retornado}, tentou retornar {quantidade}."
            )

    cursor.execute(
        "INSERT INTO movimentacao (id_produto, id_tipo, quantidade, data_hora, documento, observacao, usuario) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (produto["id_produto"], tipo["id_tipo"], quantidade, data_hora, documento, observacao, usuario),
    )
    return cursor.lastrowid


def registrar(conexao, sku, codigo, quantidade, usuario, documento=None, observacao=None, data_hora=None):
    """Registra uma movimentação e devolve o id criado.

    Se alguma regra falhar, nada é gravado (rollback) e o erro volta para quem chamou.
    """
    data_hora = data_hora or datetime.now()
    cursor = conexao.cursor(dictionary=True)
    try:
        id_mov = _validar_e_inserir(cursor, sku, codigo, quantidade, usuario, documento, observacao, data_hora)
        conexao.commit()
        return id_mov
    except Exception:
        conexao.rollback()
        raise


def registrar_troca(conexao, sku_devolvido, sku_entregue, quantidade, usuario, observacao=None, data_hora=None):
    """Registra uma troca: entra o produto devolvido e sai o produto entregue.

    As duas linhas são gravadas na mesma transação. Se a saída falhar (por exemplo,
    sem saldo do produto novo), a entrada também é desfeita.
    """
    data_hora = data_hora or datetime.now()
    cursor = conexao.cursor(dictionary=True)
    try:
        entrada = _validar_e_inserir(cursor, sku_devolvido, "TRE", quantidade, usuario, None, observacao, data_hora)
        saida = _validar_e_inserir(cursor, sku_entregue, "TRS", quantidade, usuario, None, observacao, data_hora)
        conexao.commit()
        return entrada, saida
    except Exception:
        conexao.rollback()
        raise


def historico(conexao, sku, limite=20):
    """Últimas movimentações de um produto, da mais nova para a mais antiga."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute(
        "SELECT m.id_movimentacao, m.data_hora, t.codigo, t.nome AS tipo, "
        "       m.quantidade * t.sinal AS quantidade, m.documento, m.observacao, m.usuario "
        "FROM movimentacao m "
        "JOIN tipo_movimentacao t ON t.id_tipo = m.id_tipo "
        "JOIN produto p ON p.id_produto = m.id_produto "
        "WHERE p.sku = %s "
        "ORDER BY m.data_hora DESC, m.id_movimentacao DESC "
        "LIMIT %s",
        (sku.strip().upper(), limite),
    )
    return cursor.fetchall()


def tipos(conexao):
    """Lista os tipos de movimentação para mostrar no menu."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT codigo, nome, sinal FROM tipo_movimentacao ORDER BY id_tipo")
    return cursor.fetchall()
