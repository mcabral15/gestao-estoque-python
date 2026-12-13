# Gestão de estoque em Python e MySQL

Sistema de terminal para controlar o estoque da Café Lumen, uma cafeteria fictícia que vende cápsulas de café, acessórios e máquinas. Todos os produtos, nomes e quantidades são inventados.

## Objetivo

Trabalho no estoque de uma loja e boa parte da rotina é registrar movimentações e depois descobrir por que o físico não bate com o sistema. No meu outro projeto, [controle-estoque-sql](https://github.com/mcabral15/controle-estoque-sql), fiz as consultas em SQL. Aqui a ideia foi dar um passo antes: um programa que registra as movimentações e não deixa gravar o que está errado.

O que o sistema faz:

- cadastra produtos e mostra o saldo atual de cada um;
- registra entrada, venda, troca, transferência, perda, degustação de cliente e de equipe, retorno de degustação e ajustes;
- mostra o histórico de um produto, com quem registrou cada movimentação;
- lista o que está abaixo do estoque mínimo;
- resume perdas e degustações do período e exporta para CSV;
- recebe a contagem física, aponta as divergências e procura possíveis inversões de produto.

## Regras que o sistema confere antes de gravar

| Regra | Por quê |
|---|---|
| Quantidade inteira e maior que zero | Quem diz se soma ou tira é o tipo da movimentação, não o sinal da quantidade |
| Saída não pode deixar o saldo negativo | Saldo negativo quase sempre é registro errado |
| Perda e ajuste precisam de motivo | Sem motivo não dá para investigar depois |
| Retorno de degustação não passa do que foi degustado no dia | Evita devolver para venda mais do que saiu |
| Troca grava entrada e saída juntas | Se a saída falhar, a entrada é desfeita (transação com rollback) |
| Saída trava a linha do produto (`SELECT ... FOR UPDATE`) | Duas pessoas não conseguem vender a última unidade ao mesmo tempo |

## Tecnologias

- Python 3.12 (biblioteca padrão e `mysql-connector-python`)
- MySQL 8.4
- `unittest` para os testes

## Modelo do banco

```mermaid
erDiagram
    PRODUTO ||--o{ MOVIMENTACAO : "tem"
    TIPO_MOVIMENTACAO ||--o{ MOVIMENTACAO : "classifica"
    PRODUTO ||--o{ CONTAGEM : "é contado em"

    PRODUTO {
        int id_produto PK
        varchar sku UK
        varchar nome
        varchar categoria
        varchar unidade
        int estoque_minimo
        boolean ativo
    }
    TIPO_MOVIMENTACAO {
        int id_tipo PK
        varchar codigo UK "ENT, VEN, PER..."
        varchar nome
        tinyint sinal "+1 ou -1"
        varchar descricao
    }
    MOVIMENTACAO {
        int id_movimentacao PK
        int id_produto FK
        int id_tipo FK
        int quantidade "sempre positiva"
        datetime data_hora
        varchar documento
        varchar observacao
        varchar usuario
    }
    CONTAGEM {
        int id_contagem PK
        int id_produto FK
        date data_contagem
        int quantidade_contada
        varchar usuario
    }
```

O saldo não fica guardado em coluna nenhuma: é `SUM(quantidade * sinal)` das movimentações. A view `vw_saldo` faz essa conta, e o programa consulta a view.

## Estrutura

```
sql/01_estrutura.sql       tabelas e view de saldo
sql/02_dados.sql           tipos de movimentação e produtos
src/estoque/conexao.py     conexão com o MySQL (dados de acesso por variável de ambiente)
src/estoque/produtos.py    cadastro e listagem
src/estoque/movimentacoes.py  registro das movimentações e todas as regras
src/estoque/inventario.py  contagem, divergências e possíveis inversões
src/estoque/relatorios.py  abaixo do mínimo, perdas e degustações, exportação CSV
src/estoque/__main__.py    menu do terminal
scripts/carregar_demo.py   cria o banco e registra um mês de movimentações de exemplo
tests/test_regras.py       testes das regras
docs/                      exemplo de uso e resultado dos testes
```

## Como executar

Precisa do Python 3.10 ou superior e do MySQL 8 ligado.

```
pip install -r requirements.txt
python scripts/carregar_demo.py
cd src
python -m estoque
```

O `carregar_demo.py` apaga e recria o banco `estoque_cafe` com os dados de novembro de 2026. Para começar com o banco vazio, rode só os dois scripts da pasta `sql`.

Por padrão o programa conecta como `root` sem senha em `127.0.0.1`. Para usar outro usuário, defina as variáveis antes de rodar (exemplo no PowerShell):

```
$env:ESTOQUE_USUARIO = "seu_usuario"
$env:ESTOQUE_SENHA = "sua_senha"
```

Testes (usam um banco separado, `estoque_cafe_teste`, recriado a cada teste):

```
python -m unittest discover -s tests -v
```

## Exemplos de resultado

Os exemplos usam os dados do `carregar_demo.py`. A sessão completa está em `docs/exemplo-uso.txt`.

**Divergências na contagem de 28/11/2026 e possível inversão**

```
  sku      nome                      categoria  saldo_sistema  quantidade_contada  diferenca
  CAP-004  Cápsula Lumen Intenso 10  Cápsula    42             39                  -3
  CAP-007  Cápsula Lumen Baunilha    Cápsula    19             21                  2
  CAP-008  Cápsula Lumen Caramelo    Cápsula    34             32                  -2
  ACE-004  Descalcificante           Acessório  5              4                   -1

Possíveis inversões:
  sku_sobra  produto_sobra           sku_falta  produto_falta           quantidade
  CAP-007    Cápsula Lumen Baunilha  CAP-008    Cápsula Lumen Caramelo  2
```

Baunilha sobrando 2 e Caramelo faltando 2, os dois da mesma linha: provavelmente um foi registrado no lugar do outro. O sistema não afirma isso, só mostra por onde começar a conferir.

**Regras recusando registros errados**

```
  Não foi possível: Saldo insuficiente de CAP-006: tem 5, tentou tirar 999.
  Não foi possível: Perda precisa de um motivo na observação.
```

**Testes**

```
Ran 11 tests in 3.370s

OK
```

## O que aprendi

- Separar o programa em módulos pequenos, cada um com uma responsabilidade.
- Usar transação no Python (`commit` e `rollback`) para gravar duas linhas juntas ou nenhuma.
- Passar valores para o SQL com `%s` em vez de juntar texto, para evitar SQL injection.
- Usar `SELECT ... FOR UPDATE` para travar o produto enquanto confiro o saldo.
- Escrever testes que recriam o banco do zero, para cada teste começar do mesmo ponto.

## Próximos passos

- Criar usuários no MySQL com permissões diferentes para quem só consulta e quem registra.
- Fazer uma versão com interface web.
- Ligar os dados ao Power BI para acompanhar perdas e degustações por mês.
- Testar a mesma estrutura no Oracle SQL.
