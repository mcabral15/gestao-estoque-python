"""Cria o banco estoque_cafe e registra três meses de movimentações fictícias.

Tudo é gravado pelas funções do sistema, então as regras valem aqui também
(nenhuma saída deixa saldo negativo, perdas têm motivo etc.).

Para rodar, na pasta do projeto:  python scripts/carregar_demo.py
"""

import os
import random
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import mysql.connector  # noqa: E402

from estoque import inventario, movimentacoes, produtos  # noqa: E402
from estoque.conexao import conectar  # noqa: E402
from estoque.erros import ErroEstoque  # noqa: E402

random.seed(42)  # semente fixa: toda vez que rodar, gera os mesmos dados
INICIO = date(2026, 9, 1)
FIM = date(2026, 11, 28)
USUARIOS = ("ana.estoque", "bruno.loja", "carla.loja")


def criar_banco():
    conexao = mysql.connector.connect(
        host=os.getenv("ESTOQUE_HOST", "127.0.0.1"),
        port=int(os.getenv("ESTOQUE_PORTA", "3306")),
        user=os.getenv("ESTOQUE_USUARIO", "root"),
        password=os.getenv("ESTOQUE_SENHA", ""),
    )
    cursor = conexao.cursor()
    for script in ("01_estrutura.sql", "02_dados.sql"):
        texto = re.sub(r"--[^\n]*", "", (RAIZ / "sql" / script).read_text(encoding="utf-8"))
        for comando in (c.strip() for c in texto.split(";")):
            if comando:
                cursor.execute(comando)
    conexao.commit()
    conexao.close()


def hora(dia, inicio=10, fim=21):
    return datetime(dia.year, dia.month, dia.day, random.randint(inicio, fim), random.randint(0, 59))


def main():
    criar_banco()
    conexao = conectar()
    lista = produtos.listar(conexao)
    skus = [p["sku"] for p in lista]
    capsulas = [p["sku"] for p in lista if p["sku"].startswith("CAP")]

    # Estoque inicial: uma entrada grande de cada produto no primeiro dia.
    for p in lista:
        quantidade = p["estoque_minimo"] * 2 + random.randint(0, 10)
        movimentacoes.registrar(conexao, p["sku"], "ENT", quantidade, "ana.estoque", "NF-1001",
                                data_hora=hora(INICIO, 8, 9))

    dia = INICIO
    nota = 1002
    while dia <= FIM:
        if dia.weekday() == 0:  # segunda-feira: chega reposição das cápsulas
            # o pedido completa pelo menos o estoque mínimo, com uma folga que varia
            for p in produtos.listar(conexao):
                if p["sku"] in capsulas:
                    falta = p["estoque_minimo"] + random.randint(0, 15) - int(p["saldo"])
                    movimentacoes.registrar(conexao, p["sku"], "ENT", max(random.randint(10, 25), falta),
                                            "ana.estoque", f"NF-{nota}", data_hora=hora(dia, 8, 9))
            nota += 1

        if dia.day <= 7 and dia.weekday() == 0 and dia != INICIO:
            # primeira segunda do mês: chega a reposição dos acessórios e máquinas
            for p in produtos.listar(conexao):
                if not p["sku"].startswith("CAP") and p["saldo"] < p["estoque_minimo"]:
                    movimentacoes.registrar(conexao, p["sku"], "ENT", p["estoque_minimo"] * 2 - int(p["saldo"]),
                                            "ana.estoque", f"NF-{nota}", data_hora=hora(dia, 8, 9))
            nota += 1

        for _ in range(random.randint(6, 12)):  # vendas do dia
            sku = random.choice(capsulas * 3 + skus)
            try:
                movimentacoes.registrar(conexao, sku, "VEN", random.randint(1, 4),
                                        random.choice(USUARIOS), data_hora=hora(dia))
            except ErroEstoque:
                pass  # sem saldo: no mundo real a venda não acontece

        sku = random.choice(capsulas)  # degustação de cliente e retorno do que sobrou
        degustado = random.randint(1, 3)
        try:
            movimentacoes.registrar(conexao, sku, "DGC", degustado, "bruno.loja", data_hora=hora(dia, 10, 12))
            if degustado > 1 and random.random() < 0.5:
                movimentacoes.registrar(conexao, sku, "RTD", 1, "bruno.loja", data_hora=hora(dia, 20, 21))
        except ErroEstoque:
            pass  # sem saldo do sabor sorteado: não tem degustação dele nesse dia

        if random.random() < 0.3:
            try:
                movimentacoes.registrar(conexao, random.choice(capsulas), "DGE", 1, "carla.loja",
                                        data_hora=hora(dia, 9, 10))
            except ErroEstoque:
                pass

        if random.random() < 0.25:
            motivo = random.choice(["Caixa amassada", "Embalagem violada", "Validade vencida"])
            try:
                movimentacoes.registrar(conexao, random.choice(skus), "PER", 1, "ana.estoque",
                                        observacao=motivo, data_hora=hora(dia))
            except ErroEstoque:
                pass

        if random.random() < 0.15:
            try:
                devolvido, entregue = random.sample(capsulas, 2)
                movimentacoes.registrar_troca(conexao, devolvido, entregue, 1, "carla.loja",
                                              "Cliente trocou o sabor", data_hora=hora(dia))
            except ErroEstoque:
                pass

        if dia.weekday() == 4:  # sexta: transferência para outra loja
            try:
                movimentacoes.registrar(conexao, random.choice(capsulas), "TRF", random.randint(2, 5),
                                        "ana.estoque", "TR-" + dia.strftime("%d%m"), data_hora=hora(dia, 17, 18))
            except ErroEstoque:
                pass

        dia += timedelta(days=1)

    # Contagem no último dia. A maioria bate; quatro produtos têm diferença de propósito,
    # e CAP-007/CAP-008 formam uma possível inversão (sobra de um = falta do outro).
    diferencas = {"CAP-007": 2, "CAP-008": -2, "ACE-004": -1, "CAP-004": -3}
    for p in produtos.listar(conexao):
        contado = int(p["saldo"]) + diferencas.get(p["sku"], 0)
        inventario.registrar_contagem(conexao, p["sku"], contado, "ana.estoque", FIM)

    cursor = conexao.cursor()
    cursor.execute("SELECT COUNT(*) FROM movimentacao")
    print(f"Banco estoque_cafe criado com {cursor.fetchone()[0]} movimentações e contagem em {FIM:%d/%m/%Y}.")
    conexao.close()


if __name__ == "__main__":
    main()
