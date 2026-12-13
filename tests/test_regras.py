"""Testes das regras do estoque.

Para rodar, na pasta do projeto:  python -m unittest discover -s tests -v
Precisa do MySQL ligado. Os testes usam um banco separado (estoque_cafe_teste).
"""

import unittest
from datetime import date, datetime

from apoio import recriar_banco

from estoque import inventario, movimentacoes, produtos, relatorios
from estoque.erros import ErroEstoque

HOJE = datetime(2026, 12, 1, 10, 0)


def saldo(conexao, sku):
    for linha in produtos.listar(conexao):
        if linha["sku"] == sku:
            return int(linha["saldo"])
    raise AssertionError(f"{sku} não encontrado")


def total_movimentacoes(conexao):
    cursor = conexao.cursor()
    cursor.execute("SELECT COUNT(*) FROM movimentacao")
    return cursor.fetchone()[0]


class TesteRegras(unittest.TestCase):

    def setUp(self):
        # Cada teste começa com o banco limpo, para um não interferir no outro.
        self.conexao = recriar_banco()
        movimentacoes.registrar(self.conexao, "CAP-001", "ENT", 50, "teste", "NF-100", data_hora=HOJE)
        movimentacoes.registrar(self.conexao, "CAP-002", "ENT", 30, "teste", "NF-100", data_hora=HOJE)

    def tearDown(self):
        self.conexao.close()

    def test_entrada_e_venda_atualizam_saldo(self):
        movimentacoes.registrar(self.conexao, "CAP-001", "VEN", 8, "teste", data_hora=HOJE)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 42)

    def test_saida_maior_que_saldo_e_recusada(self):
        antes = total_movimentacoes(self.conexao)
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar(self.conexao, "CAP-001", "VEN", 51, "teste", data_hora=HOJE)
        self.assertEqual(total_movimentacoes(self.conexao), antes)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 50)

    def test_quantidade_invalida_e_recusada(self):
        for quantidade in (0, -3, 2.5):
            with self.assertRaises(ErroEstoque):
                movimentacoes.registrar(self.conexao, "CAP-001", "ENT", quantidade, "teste")

    def test_produto_e_tipo_inexistentes(self):
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar(self.conexao, "XXX-999", "ENT", 1, "teste")
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar(self.conexao, "CAP-001", "ZZZ", 1, "teste")

    def test_perda_precisa_de_motivo(self):
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar(self.conexao, "CAP-001", "PER", 1, "teste", data_hora=HOJE)
        movimentacoes.registrar(self.conexao, "CAP-001", "PER", 1, "teste",
                                observacao="Caixa amassada", data_hora=HOJE)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 49)

    def test_retorno_nao_passa_da_degustacao_do_dia(self):
        movimentacoes.registrar(self.conexao, "CAP-001", "DGC", 2, "teste", data_hora=HOJE)
        movimentacoes.registrar(self.conexao, "CAP-001", "RTD", 1, "teste", data_hora=HOJE)
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar(self.conexao, "CAP-001", "RTD", 2, "teste", data_hora=HOJE)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 49)

    def test_troca_sem_saldo_desfaz_a_entrada(self):
        antes = total_movimentacoes(self.conexao)
        # CAP-003 não tem saldo: a saída falha e a entrada do CAP-001 também é desfeita.
        with self.assertRaises(ErroEstoque):
            movimentacoes.registrar_troca(self.conexao, "CAP-001", "CAP-003", 1, "teste", data_hora=HOJE)
        self.assertEqual(total_movimentacoes(self.conexao), antes)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 50)

    def test_troca_valida_grava_duas_linhas(self):
        movimentacoes.registrar_troca(self.conexao, "CAP-001", "CAP-002", 1, "teste", data_hora=HOJE)
        self.assertEqual(saldo(self.conexao, "CAP-001"), 51)
        self.assertEqual(saldo(self.conexao, "CAP-002"), 29)

    def test_divergencia_e_inversao(self):
        dia = date(2026, 12, 1)
        inventario.registrar_contagem(self.conexao, "CAP-001", 47, "teste", dia)  # falta 3
        inventario.registrar_contagem(self.conexao, "CAP-002", 33, "teste", dia)  # sobra 3
        diferencas = {d["sku"]: d["diferenca"] for d in inventario.divergencias(self.conexao, dia)}
        self.assertEqual(diferencas, {"CAP-001": -3, "CAP-002": 3})
        pares = inventario.possiveis_inversoes(self.conexao, dia)
        self.assertEqual(len(pares), 1)
        self.assertEqual((pares[0]["sku_sobra"], pares[0]["sku_falta"]), ("CAP-002", "CAP-001"))

    def test_sku_duplicado_e_recusado(self):
        with self.assertRaises(ErroEstoque):
            produtos.cadastrar(self.conexao, "cap-001", "Outro", "Cápsula", "caixa", 1)

    def test_abaixo_do_minimo(self):
        skus = [linha["sku"] for linha in relatorios.abaixo_do_minimo(self.conexao)]
        self.assertNotIn("CAP-001", skus)  # 50 com mínimo 30
        self.assertIn("CAP-003", skus)     # 0 com mínimo 20


if __name__ == "__main__":
    unittest.main()
