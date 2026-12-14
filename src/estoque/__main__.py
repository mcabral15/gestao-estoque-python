"""Menu do sistema no terminal.

Para rodar, dentro da pasta src:  python -m estoque
"""

from datetime import date, datetime

from mysql.connector import Error as ErroMySQL

from . import inventario, movimentacoes, produtos, relatorios
from .conexao import conectar
from .erros import ErroEstoque


# ----------------------------------------------------------------- funções de apoio

def mostrar_tabela(linhas):
    """Imprime uma lista de dicionários como tabela, com as colunas alinhadas."""
    if not linhas:
        print("  (nenhum registro)")
        return
    colunas = list(linhas[0].keys())
    larguras = {c: max(len(str(c)), *(len(str(l[c])) for l in linhas)) for c in colunas}
    print("  " + "  ".join(str(c).ljust(larguras[c]) for c in colunas))
    print("  " + "  ".join("-" * larguras[c] for c in colunas))
    for linha in linhas:
        print("  " + "  ".join(str(linha[c] if linha[c] is not None else "").ljust(larguras[c]) for c in colunas))


def ler_inteiro(pergunta):
    """Pergunta até a pessoa digitar um número inteiro."""
    while True:
        texto = input(pergunta).strip()
        try:
            return int(texto)
        except ValueError:
            print("  Digite um número inteiro.")


def ler_data(pergunta, padrao):
    texto = input(f"{pergunta} [{padrao:%d/%m/%Y}]: ").strip()
    if not texto:
        return padrao
    return datetime.strptime(texto, "%d/%m/%Y").date()


# ----------------------------------------------------------------- ações do menu

def acao_listar(conexao, usuario):
    mostrar_tabela(produtos.listar(conexao))


def acao_cadastrar(conexao, usuario):
    sku = input("SKU: ")
    nome = input("Nome: ")
    print(f"Categorias: {', '.join(produtos.CATEGORIAS)}")
    categoria = input("Categoria: ").strip().capitalize()
    unidade = input("Unidade (caixa, un...): ").strip() or "un"
    minimo = ler_inteiro("Estoque mínimo: ")
    produtos.cadastrar(conexao, sku, nome, categoria, unidade, minimo)
    print("  Produto cadastrado.")


def acao_movimentar(conexao, usuario):
    mostrar_tabela(movimentacoes.tipos(conexao))
    codigo = input("Código do tipo: ")
    if codigo.strip().upper() in ("TRE", "TRS"):
        print("  Para troca use a opção 4 do menu, que registra a entrada e a saída juntas.")
        return
    sku = input("SKU do produto: ")
    quantidade = ler_inteiro("Quantidade: ")
    documento = input("Documento (nota fiscal, pedido) ou Enter: ").strip() or None
    observacao = input("Observação ou Enter: ").strip() or None
    id_mov = movimentacoes.registrar(conexao, sku, codigo, quantidade, usuario, documento, observacao)
    print(f"  Movimentação {id_mov} registrada.")


def acao_troca(conexao, usuario):
    devolvido = input("SKU devolvido pelo cliente: ")
    entregue = input("SKU entregue ao cliente: ")
    quantidade = ler_inteiro("Quantidade: ")
    observacao = input("Observação ou Enter: ").strip() or None
    movimentacoes.registrar_troca(conexao, devolvido, entregue, quantidade, usuario, observacao)
    print("  Troca registrada (entrada e saída).")


def acao_historico(conexao, usuario):
    sku = input("SKU: ")
    mostrar_tabela(movimentacoes.historico(conexao, sku))


def acao_abaixo_minimo(conexao, usuario):
    mostrar_tabela(relatorios.abaixo_do_minimo(conexao))


def acao_perdas(conexao, usuario):
    hoje = date.today()
    inicio = ler_data("Início", hoje.replace(day=1))
    fim = ler_data("Fim", hoje)
    linhas = relatorios.perdas_e_degustacoes(conexao, inicio, fim)
    mostrar_tabela(linhas)
    if linhas and input("Exportar para CSV? (s/n) ").strip().lower() == "s":
        caminho = relatorios.exportar_csv(linhas, f"relatorios/perdas_{inicio:%Y%m%d}_{fim:%Y%m%d}.csv")
        print(f"  Arquivo salvo em {caminho}")


def acao_contagem(conexao, usuario):
    sku = input("SKU contado: ")
    quantidade = ler_inteiro("Quantidade contada: ")
    inventario.registrar_contagem(conexao, sku, quantidade, usuario)
    print("  Contagem registrada.")


def acao_divergencias(conexao, usuario):
    dia = ler_data("Data da contagem", date.today())
    print("\nDivergências:")
    mostrar_tabela(inventario.divergencias(conexao, dia))
    print("\nPossíveis inversões:")
    mostrar_tabela(inventario.possiveis_inversoes(conexao, dia))


OPCOES = {
    "1": ("Listar produtos e saldo", acao_listar),
    "2": ("Cadastrar produto", acao_cadastrar),
    "3": ("Registrar movimentação", acao_movimentar),
    "4": ("Registrar troca", acao_troca),
    "5": ("Histórico de um produto", acao_historico),
    "6": ("Produtos abaixo do mínimo", acao_abaixo_minimo),
    "7": ("Perdas e degustações do período", acao_perdas),
    "8": ("Registrar contagem física", acao_contagem),
    "9": ("Divergências e possíveis inversões", acao_divergencias),
}


def main():
    print("Café Lumen | Controle de estoque")
    usuario = input("Seu nome de usuário: ").strip() or "anonimo"

    try:
        conexao = conectar()
    except ErroMySQL as erro:
        print(f"Não consegui conectar no banco: {erro}")
        return

    while True:
        print()
        for chave, (texto, _) in OPCOES.items():
            print(f"  {chave}. {texto}")
        print("  0. Sair")
        escolha = input("Opção: ").strip()
        if escolha == "0":
            break
        if escolha not in OPCOES:
            print("  Opção inválida.")
            continue
        try:
            OPCOES[escolha][1](conexao, usuario)
        except ErroEstoque as erro:
            # Regra de negócio: mostra o motivo e volta para o menu.
            print(f"  Não foi possível: {erro}")
        except ValueError:
            print("  Data inválida. Use o formato dd/mm/aaaa.")
        except ErroMySQL as erro:
            # 1142 e 1143: o usuário do MySQL não tem permissão na tabela ou na coluna.
            conexao.rollback()
            if erro.errno in (1142, 1143):
                print("  Seu usuário do MySQL não tem permissão para fazer isso.")
            else:
                print(f"  Erro do banco: {erro.msg}")

    conexao.close()
    print("Até mais.")


if __name__ == "__main__":
    main()
