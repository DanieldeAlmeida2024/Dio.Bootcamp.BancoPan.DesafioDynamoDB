# Catálogo de músicas DynamoDB — especificação

> **DYN-DOC** · versão 1.1.1 · 20/12/2026 · [histórico de versões](../controle/VERSIONAMENTO.md).

## Problema e limite
Laboratório de acesso a dados NoSQL que cadastra, consulta, lista e exclui músicas. O código usa a API `boto3.resource('dynamodb')`, com DynamoDB Local como destino padrão; acessar AWS real exige a opção explícita `--aws`. O exercício preserva exemplos em `src/itemmusic.json`, `src/batchmusic.json` e `src/keyconditions.json`.

## Modelo físico e chaves
A tabela é `Music` por padrão. Chave particionada `Artist` (HASH) e chave de classificação `SongTitle` (RANGE), ambas `S`. O atributo adicional `AlbumTitle` não participa da identidade. O comando `criar-tabela` usa `BillingMode='PAY_PER_REQUEST'`, inclusive quando o usuário opta por AWS real, o que pode gerar custos.

## Operações e contratos do código
| Operação CLI | Método adaptador | Protocolo boto3 | Retorno |
|---|---|---|---|
| `cadastrar --artista --titulo [--album]` | `RepositorioMusicas.cadastrar` | `put_item` | Objeto com Artist/SongTitle/AlbumTitle |
| `consultar --artista --titulo` | `consultar` | `get_item` | Item ou `None` |
| `excluir --artista --titulo` | `excluir` | `delete_item` | `excluido` indica se havia um item para a chave |
| `listar --limite [--chave-continuacao JSON]` | `listar_pagina` | `scan` | `itens` e `proxima_chave` |
| `criar-tabela` | recurso DynamoDB | `describe_table/create_table` | Confirma o nome quando a tabela fica ativa |

`RepositorioMusicas.validar` exige artista e título não vazios após `strip`, limitados a 120 e 200 caracteres respectivamente. O scan aceita limite entre 1 e 100. A CLI aceita o objeto JSON de `proxima_chave` em `--chave-continuacao`, com os campos `Artist` e `SongTitle` como textos não vazios. O repositório transmite essa chave como `ExclusiveStartKey`. A paginação termina quando `proxima_chave` é `null`.

## Preparação local
```bash
python -m pip install -r requirements.txt
# inicie DynamoDB Local separadamente na porta 8000
python principal.py criar-tabela
python principal.py cadastrar --artista "Elis Regina" --titulo "Exemplo" --album "Disco"
python principal.py consultar --artista "Elis Regina" --titulo "Exemplo"
python -m unittest discover -s tests -v
```

## Decisões e riscos
- O cadastro usa uma condição de escrita para preservar o item já existente com a mesma chave.
- `scan` percorre a tabela e tem custo crescente; para consultas por artista avaliar `query` e índices apropriados.
- A exclusão de uma chave ausente mantém a tabela e retorna `excluido: false`.
- `boto3` usa credenciais locais fictícias exclusivamente para DynamoDB Local; nunca versionar chaves AWS reais.
- O CI roda a suíte unitária. O plano registra a verificação de paginação em DynamoDB Local.
