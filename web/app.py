"""Versão web do sistema de estoque, feita com Flask.

Usa os mesmos módulos do programa de terminal (src/estoque), então as regras são as
mesmas: quem valida e grava é o código que já existia. Aqui só ficam as páginas.

Para rodar, na pasta do projeto:
    pip install -r requirements.txt
    python web/app.py
e abra http://127.0.0.1:5000 no navegador.

É feito para rodar só no próprio computador (não tem login de verdade). O nome digitado
no topo da página vai para a coluna usuario das movimentações, como no terminal.
"""

import io
import sys
from datetime import date, datetime
from pathlib import Path

from flask import Flask, Response, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error as ErroMySQL

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from estoque import inventario, movimentacoes, produtos, relatorios  # noqa: E402
from estoque.conexao import conectar  # noqa: E402
from estoque.erros import ErroEstoque  # noqa: E402

app = Flask(__name__)
# Chave usada só para guardar o nome do usuário e as mensagens entre uma página e outra.
app.secret_key = "estoque-local"


def usuario_atual():
    return session.get("usuario") or "anonimo"


def ler_data(texto, padrao):
    if not texto:
        return padrao
    return datetime.strptime(texto, "%Y-%m-%d").date()


def executar(acao):
    """Abre a conexão, roda a ação e transforma os erros em mensagem na tela."""
    conexao = conectar()
    try:
        return acao(conexao)
    except ErroEstoque as erro:
        flash(f"Não foi possível: {erro}", "erro")
    except ErroMySQL as erro:
        conexao.rollback()
        if erro.errno in (1142, 1143):
            flash("Seu usuário do MySQL não tem permissão para fazer isso.", "erro")
        else:
            flash(f"Erro do banco: {erro.msg}", "erro")
    finally:
        conexao.close()
    return None


@app.post("/usuario")
def trocar_usuario():
    session["usuario"] = request.form.get("usuario", "").strip() or "anonimo"
    return redirect(request.referrer or url_for("saldo"))


@app.get("/")
def saldo():
    linhas = executar(produtos.listar) or []
    return render_template("saldo.html", linhas=linhas)


@app.get("/produto/<sku>")
def historico(sku):
    linhas = executar(lambda c: movimentacoes.historico(c, sku, limite=50)) or []
    return render_template("historico.html", sku=sku.upper(), linhas=linhas)


@app.route("/movimentar", methods=["GET", "POST"])
def movimentar():
    if request.method == "POST":
        f = request.form
        try:
            quantidade = int(f.get("quantidade", ""))
        except ValueError:
            flash("A quantidade precisa ser um número inteiro.", "erro")
            return redirect(url_for("movimentar"))
        id_mov = executar(lambda c: movimentacoes.registrar(
            c, f["sku"], f["codigo"], quantidade, usuario_atual(),
            f.get("documento") or None, f.get("observacao") or None))
        if id_mov:
            flash(f"Movimentação {id_mov} registrada.", "ok")
        return redirect(url_for("movimentar"))

    dados = executar(lambda c: (movimentacoes.tipos(c), produtos.listar(c))) or ([], [])
    tipos = [t for t in dados[0] if t["codigo"] not in ("TRE", "TRS")]
    return render_template("movimentar.html", tipos=tipos, produtos=dados[1])


@app.route("/troca", methods=["GET", "POST"])
def troca():
    if request.method == "POST":
        f = request.form
        try:
            quantidade = int(f.get("quantidade", ""))
        except ValueError:
            flash("A quantidade precisa ser um número inteiro.", "erro")
            return redirect(url_for("troca"))
        ids = executar(lambda c: movimentacoes.registrar_troca(
            c, f["devolvido"], f["entregue"], quantidade, usuario_atual(), f.get("observacao") or None))
        if ids:
            flash("Troca registrada (entrada e saída).", "ok")
        return redirect(url_for("troca"))
    lista = executar(produtos.listar) or []
    return render_template("troca.html", produtos=lista)


@app.get("/relatorios")
def relatorio_perdas():
    hoje = date.today()
    inicio = ler_data(request.args.get("inicio"), hoje.replace(day=1))
    fim = ler_data(request.args.get("fim"), hoje)
    dados = executar(lambda c: (relatorios.perdas_e_degustacoes(c, inicio, fim),
                                relatorios.abaixo_do_minimo(c))) or ([], [])
    return render_template("relatorios.html", inicio=inicio, fim=fim, perdas=dados[0], abaixo=dados[1])


@app.get("/relatorios/perdas.csv")
def perdas_csv():
    inicio = ler_data(request.args.get("inicio"), date.today().replace(day=1))
    fim = ler_data(request.args.get("fim"), date.today())
    linhas = executar(lambda c: relatorios.perdas_e_degustacoes(c, inicio, fim)) or []
    saida = io.StringIO()
    if linhas:
        saida.write(";".join(linhas[0].keys()) + "\n")
        for linha in linhas:
            saida.write(";".join(str(v) for v in linha.values()) + "\n")
    nome = f"perdas_{inicio:%Y%m%d}_{fim:%Y%m%d}.csv"
    # utf-8-sig para o Excel em português abrir os acentos certo
    return Response(saida.getvalue().encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={nome}"})


@app.route("/inventario", methods=["GET", "POST"])
def inventario_pagina():
    if request.method == "POST":
        f = request.form
        try:
            quantidade = int(f.get("quantidade", ""))
            dia = ler_data(f.get("data"), date.today())
        except ValueError:
            flash("Confira a quantidade e a data.", "erro")
            return redirect(url_for("inventario_pagina"))
        if executar(lambda c: inventario.registrar_contagem(c, f["sku"], quantidade, usuario_atual(), dia) or True):
            flash("Contagem registrada.", "ok")
        return redirect(url_for("inventario_pagina", data=dia.isoformat()))

    dia = ler_data(request.args.get("data"), date.today())
    dados = executar(lambda c: (inventario.divergencias(c, dia), inventario.possiveis_inversoes(c, dia),
                                produtos.listar(c))) or ([], [], [])
    return render_template("inventario.html", dia=dia, divergencias=dados[0], inversoes=dados[1], produtos=dados[2])


if __name__ == "__main__":
    app.run(debug=False)
