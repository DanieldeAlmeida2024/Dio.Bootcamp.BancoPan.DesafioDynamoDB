# Versionamento dos documentos DynamoDB

## DYN-DOC v1.1.0 · 11/12/2026

- A CLI aceita `listar --chave-continuacao` e valida o formato da próxima chave antes de abrir a conexão.
- A especificação, o plano e o diagrama de sequência descrevem o percurso até `proxima_chave: null`.
- A suíte unitária passou com 8 testes. No DynamoDB Local em memória, a CLI recuperou 5 músicas em páginas de 2, 2 e 1, sem duplicatas, e rejeitou uma chave incompleta. O teste usou dados sintéticos.

## DYN-DOC v1.0.0 · 11/11/2026

**DYN-DOC v1.0.0**, 11/11/2026. Código analisado: `06ee79293492067989f546584654844e11cd4281`.

| Arquivo | Versão | Justificativa |
|---|---|---|
| [Projeto](../projeto/ESPECIFICACAO.md) | 1.0.0 | Chave composta e CRUD boto3 |
| [UML](../uml/README.md) | 1.0.0 | Modelo da tabela, componentes e paginação |
| [Testes](../testes/PLANO_DE_TESTES.md) | 1.0.0 | Suíte fake e integração pendente |

Política: **MAJOR** para mudança da chave ou contrato, **MINOR** para novos comandos/atributos, **PATCH** para correção documental. Cada versão precisa apontar SHA e evidências do ambiente, diferenciando unitário, DynamoDB Local e AWS real.
