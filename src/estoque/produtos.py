"""Cadastro e consulta de produtos."""

from .erros import ErroEstoque

CATEGORIAS = ("Cápsula", "Acessório", "Máquina")


def cadastrar(conexao, sku, nome, categoria, unidade, estoque_minimo):
    """Cadastra um produto novo e devolve o id criado."""
    sku = sku.strip().upper()
    nome = nome.strip()

    if not sku or not nome:
        raise ErroEstoque("SKU e nome são obrigatórios.")
    if categoria not in CATEGORIAS:
        raise ErroEstoque(f"Categoria inválida. Use uma destas: {', '.join(CATEGORIAS)}.")
    if estoque_minimo < 0:
        raise ErroEstoque("O estoque mínimo não pode ser negativo.")
    if buscar_por_sku(conexao, sku) is not None:
        raise ErroEstoque(f"Já existe um produto com o SKU {sku}.")

    cursor = conexao.cursor()
    # Os %s são preenchidos pelo conector. Nunca monto o SQL juntando texto do
    # usuário, para evitar SQL injection.
    cursor.execute(
        "INSERT INTO produto (sku, nome, categoria, unidade, estoque_minimo) "
        "VALUES (%s, %s, %s, %s, %s)",
        (sku, nome, categoria, unidade, estoque_minimo),
    )
    conexao.commit()
    return cursor.lastrowid


def buscar_por_sku(conexao, sku):
    """Devolve o produto como dicionário, ou None se não existir."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT * FROM produto WHERE sku = %s", (sku.strip().upper(),))
    return cursor.fetchone()


def listar(conexao):
    """Lista os produtos ativos com o saldo atual (vem da view vw_saldo)."""
    cursor = conexao.cursor(dictionary=True)
    cursor.execute("SELECT sku, nome, categoria, unidade, estoque_minimo, saldo FROM vw_saldo ORDER BY sku")
    return cursor.fetchall()
