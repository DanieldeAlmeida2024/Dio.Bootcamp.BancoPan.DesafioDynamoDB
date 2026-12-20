# Plano de testes — catálogo DynamoDB

> **DYN-DOC** · versão 1.1.1 · 20/12/2026 · [histórico de versões](../controle/VERSIONAMENTO.md).

## Evidência existente
A suíte `tests/test_musicas.py` usa `TabelaFalsa` que implementa `put_item`, `get_item`, `delete_item` e `scan`. São testes de regras/adaptador **sem serviço DynamoDB**.

| Caso | Situação | Verificação |
|---|---|---|
| DYN-T01 | Automatizado — `test_crud` | Cadastrar, consultar, listar e excluir uma música |
| DYN-T02 | Automatizado — `test_chaves_invalidas` | Artista vazio rejeitado com `ErroValidacao` |
| DYN-T03 | Automatizado — `test_paginacao` | Limite 999 é recusado |
| DYN-T04 | Pendente | Título vazio/200/201 caracteres |
| DYN-T05 | Pendente | Artista de 120 e 121 caracteres |
| DYN-T06 | Automatizado — `test_cadastro_duplicado_nao_apaga_album_antigo` | Cadastro repetido mantém o álbum original |
| DYN-T07 | Automatizado na suíte unitária e verificado em DynamoDB Local | O teste unitário verifica o envio da chave da primeira página. A integração percorre três páginas até `null` e confere que cada item aparece uma vez. |
| DYN-T08 | Pendente | `scan` de tabela vazia |
| DYN-T09 | Pendente | Serviço offline e tratamento de exceção boto3 |
| DYN-T10 | Pendente | Comando AWS real exigindo `--aws` e credenciais válidas |
| DYN-T11 | Automatizado — `test_cli_aguarda_tabela_antes_de_anunciar_disponibilidade` | Espera pela tabela ativa em criação, reexecução e criação concorrente antes de anunciar disponibilidade. |
| DYN-T12 | Automatizado — `test_cli_recusa_chave_invalida_antes_de_criar_recurso` | Rejeitar JSON inválido ou chave fora do contrato com código 2 antes de conectar |

## Camadas de execução
1. **Unitário:** `python -m unittest discover -s tests -v`; sem rede.
2. **Integração local:** DynamoDB Local com tabela `Music`, chave composta e operações reais.
3. **Nuvem autorizada:** somente ambiente AWS dedicado, orçamento e política IAM de menor privilégio; não utilizar dados pessoais.

## Critério de liberação
Nenhuma exceção não tratada, identidade de item preservada, paginação documentada e nenhuma operação AWS real sem opção/credencial explícitas. Evidência precisa incluir commit, endpoint, modo local/AWS e resultado.
