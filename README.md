# Gestão de estoque em Python e MySQL

Sistema para controlar o estoque da Café Lumen, que roda no terminal e também como site no navegador. A Café Lumen é uma cafeteria fictícia que vende cápsulas de café, acessórios e máquinas. Todos os produtos, nomes e quantidades são inventados.

![Página de inventário](prints/web-inventario.png)

**Resultado principal:** o sistema recusa registro errado antes de gravar e, depois da contagem, mostra as divergências e os produtos que podem ter sido trocados entre si.

## Objetivo

Trabalho no estoque de uma loja e boa parte da rotina é registrar movimentações e depois descobrir por que o físico não bate com o sistema. No meu outro projeto, [controle-estoque-sql](https://github.com/mcabral15/controle-estoque-sql), fiz as consultas em SQL. Aqui a ideia foi dar um passo antes: um programa que registra as movimentações e não deixa gravar o que está errado.

O que o sistema faz:

- cadastra produtos e mostra o saldo atual de cada um;
- registra entrada, venda, troca, transferência, perda, degustação de cliente e de equipe, retorno de degustação e ajustes;
- mostra o histórico de um produto, com quem registrou cada movimentação;
- lista o que está abaixo do estoque mínimo;
- resume perdas e degustações do período e exporta para CSV;
- recebe a contagem física, aponta as divergências e procura possíveis inversões de produto;
- separa no MySQL quem só consulta, quem registra e quem cadastra produto;
- mostra perdas e degustações por semana e por mês num painel do Power BI.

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
- Flask, para a versão web
- MySQL 8.4
- Oracle Database Free (só para testar a estrutura em outro banco, ainda estou aprendendo)
- Power BI Desktop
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
sql/03_usuarios.sql        usuários do MySQL com permissões diferentes
sql/oracle/                a mesma estrutura e as consultas escritas para o Oracle
src/estoque/conexao.py     conexão com o MySQL (dados de acesso por variável de ambiente)
src/estoque/produtos.py    cadastro e listagem
src/estoque/movimentacoes.py  registro das movimentações e todas as regras
src/estoque/inventario.py  contagem, divergências e possíveis inversões
src/estoque/relatorios.py  abaixo do mínimo, perdas e degustações, exportação CSV
src/estoque/__main__.py    menu do terminal
web/                       versão web (Flask), que usa os mesmos módulos de src/estoque
powerbi/                   painel de perdas e degustações ligado ao MySQL
scripts/carregar_demo.py   cria o banco e registra três meses de movimentações de exemplo
scripts/testar_permissoes.py  testa o que cada usuário do MySQL consegue fazer
scripts/comparar_oracle.py    copia os dados do MySQL para o Oracle e compara as consultas
tests/test_regras.py       testes das regras
docs/                      exemplo de uso e resultado dos testes
prints/                    telas do site e do Power BI
```

## Como executar

Precisa do Python 3.10 ou superior e do MySQL 8 ligado.

```
pip install -r requirements.txt
python scripts/carregar_demo.py
cd src
python -m estoque
```

O `carregar_demo.py` apaga e recria o banco `estoque_cafe` com os dados de setembro a novembro de 2026. Para começar com o banco vazio, rode só os dois scripts da pasta `sql`.

Por padrão o programa conecta como `root` sem senha em `127.0.0.1`. Para usar outro usuário, defina as variáveis antes de rodar (exemplo no PowerShell):

```
$env:ESTOQUE_USUARIO = "seu_usuario"
$env:ESTOQUE_SENHA = "sua_senha"
```

Versão web (abre em http://127.0.0.1:5000):

```
python web/app.py
```

Testes (usam um banco separado, `estoque_cafe_teste`, recriado a cada teste):

```
python -m unittest discover -s tests -v
```

## Usuários do MySQL

Até então o programa entrava como `root`, que pode tudo. O `sql/03_usuarios.sql` cria três perfis (roles) e um usuário de exemplo para cada:

| Perfil | Usuário de exemplo | O que pode |
|---|---|---|
| `estoque_consulta` | `consulta_loja` | só consultar saldo, histórico e relatórios |
| `estoque_registro` | `operador_estoque` | também registrar movimentação e contagem |
| `estoque_gerente` | `gerente_estoque` | também cadastrar e alterar produto |

Ninguém tem `UPDATE` ou `DELETE` em `movimentacao`. Registro errado não se apaga, se corrige com um ajuste, que exige motivo e fica com o nome de quem fez. Uma coisa que eu não sabia: o `SELECT ... FOR UPDATE` que trava o produto antes de conferir o saldo precisa da permissão `LOCK TABLES`. Sem ela o operador não conseguia registrar nem uma venda.

Para entrar com um desses usuários, é só trocar as variáveis `ESTOQUE_USUARIO` e `ESTOQUE_SENHA`. Quando o banco recusa, o menu e o site mostram "Seu usuário do MySQL não tem permissão para fazer isso" em vez de fechar com erro. O `scripts/testar_permissoes.py` roda as mesmas ações com cada usuário e desfaz tudo no final:

```
ação                  consulta_loja     operador_estoque  gerente_estoque
listar produtos       permitido         permitido         permitido
registrar venda       negado (1142)     permitido         permitido
registrar contagem    negado (1142)     permitido         permitido
cadastrar produto     negado (1142)     negado (1142)     permitido
apagar movimentação   negado (1142)     negado (1142)     negado (1142)
alterar movimentação  negado (1142)     negado (1142)     negado (1142)
```

## Versão web

Fiz com Flask para não reescrever nada: as páginas chamam as mesmas funções de `src/estoque`, então as regras são as mesmas do terminal. Tem páginas de saldo (com os produtos abaixo do mínimo em vermelho), histórico, movimentação, troca, inventário e relatórios com download em CSV. É feita para rodar só no próprio computador, não tem login de verdade.

A página de inventário está na imagem do começo. Esta é a de relatórios:

![Página de relatórios](prints/web-relatorios.png)

## Painel no Power BI

O arquivo `powerbi/painel-perdas.pbip` lê o MySQL direto (parâmetros `ServidorMySQL` e `BancoMySQL`). As medidas separam perda, degustação de cliente, degustação de equipe e retorno, e a degustação líquida é o degustado menos o que voltou para venda. Dá para filtrar por mês e por categoria, e a tabela "Quem registrou" mostra quanto cada usuário lançou.

![Painel de perdas e degustações](prints/powerbi-perdas.png)

Nos três meses de exemplo foram 18 perdas e 186 cápsulas degustadas, das quais 25 voltaram para venda. A degustação líquida caiu de 61 em setembro para 43 em novembro.

## Testando no Oracle

Quis ver se a mesma estrutura funcionava em outro banco, já que muita empresa usa Oracle. Instalei o Oracle Database Free e reescrevi os scripts na pasta `sql/oracle`. O que mais mudou:

| MySQL | Oracle |
|---|---|
| `CREATE DATABASE` | cada usuário já é um schema (`00_usuario.sql`) |
| `AUTO_INCREMENT` | `GENERATED BY DEFAULT AS IDENTITY` |
| `DATETIME` | `DATE`, que no Oracle também guarda a hora |
| `BOOLEAN` | `NUMBER(1)` com `CHECK (ativo IN (0, 1))` |
| `DATE(data_hora)` | `TRUNC(data_hora)` |
| `DATE_FORMAT(data, '%Y-%m')` | `TO_CHAR(data, 'YYYY-MM')` |
| `LIMIT 20` | `FETCH FIRST 20 ROWS ONLY` |
| apelido da coluna no `HAVING` | não pode, a conta tem que ser repetida |

O programa em Python continua só no MySQL. Para comparar, o `scripts/comparar_oracle.py` copia as tabelas do MySQL para o Oracle (com a biblioteca `oracledb`, que não precisa do cliente do Oracle instalado) e roda as mesmas perguntas nos dois:

```
Comparando as consultas:
  saldo de cada produto          igual (15 linhas)
  perdas e degustação por mês    igual (3 linhas)
  divergências de 28/11/2026     igual (4 linhas)
```

O resultado completo das consultas do `03_consultas.sql` no Oracle está em `docs/resultado-consultas-oracle.txt`. Se o seu Oracle tiver outro nome de serviço, defina a variável `ORACLE_DSN` (o padrão é `localhost:1521/FREEPDB1`).

## Exemplos de resultado

Os exemplos usam os dados do `carregar_demo.py`. A sessão completa está em `docs/exemplo-uso.txt`.

**Divergências na contagem de 28/11/2026 e possível inversão**

```
  sku      nome                      categoria  saldo_sistema  quantidade_contada  diferenca
  CAP-004  Cápsula Lumen Intenso 10  Cápsula    35             32                  -3
  CAP-007  Cápsula Lumen Baunilha    Cápsula    0              2                   2
  CAP-008  Cápsula Lumen Caramelo    Cápsula    15             13                  -2
  ACE-004  Descalcificante           Acessório  6              5                   -1

Possíveis inversões:
  sku_sobra  produto_sobra           sku_falta  produto_falta           quantidade
  CAP-007    Cápsula Lumen Baunilha  CAP-008    Cápsula Lumen Caramelo  2
```

Baunilha sobrando 2 (o sistema diz que acabou) e Caramelo faltando 2, os dois da mesma linha: provavelmente um foi registrado no lugar do outro. O sistema não afirma isso, só mostra por onde começar a conferir.

**Regras recusando registros errados**

```
  Não foi possível: Saldo insuficiente de CAP-006: tem 3, tentou tirar 999.
  Não foi possível: Perda precisa de um motivo na observação.
```

**Testes**

```
Ran 11 tests in 2.681s

OK
```

## O que aprendi

- Separar o programa em módulos pequenos, cada um com uma responsabilidade.
- Usar transação no Python (`commit` e `rollback`) para gravar duas linhas juntas ou nenhuma.
- Passar valores para o SQL com `%s` em vez de juntar texto, para evitar SQL injection.
- Usar `SELECT ... FOR UPDATE` para travar o produto enquanto confiro o saldo.
- Escrever testes que recriam o banco do zero, para cada teste começar do mesmo ponto.
- Dar permissão por função no MySQL com roles, e que o `FOR UPDATE` também depende de permissão.
- Reaproveitar o mesmo código em duas interfaces (terminal e web) deixando as regras fora delas.
- Ligar o Power BI direto no MySQL e montar medidas em DAX para cada tipo de movimentação.
- As diferenças de SQL entre MySQL e Oracle, principalmente nas funções de data.
