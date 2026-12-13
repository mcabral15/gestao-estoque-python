"""Erros das regras de negócio.

Criei um tipo de erro próprio para separar "o usuário fez algo que a regra não
permite" de um erro do programa. O menu mostra a mensagem desse erro para o
usuário e continua rodando.
"""


class ErroEstoque(Exception):
    """Operação recusada por uma regra do estoque."""
