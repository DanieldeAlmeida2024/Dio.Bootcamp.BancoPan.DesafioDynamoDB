import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from aplicacao.repositorio import RepositorioMusicas, ErroValidacao
from principal import main

class TabelaFalsa:
    def __init__(self): self.dados = {}
    def put_item(self, Item, ConditionExpression):
        assert ConditionExpression == 'attribute_not_exists(Artist)'
        chave = (Item['Artist'], Item['SongTitle'])
        if chave in self.dados:
            erro = RuntimeError('condição do DynamoDB violada')
            erro.response = {'Error': {'Code': 'ConditionalCheckFailedException'}}
            raise erro
        self.dados[chave] = Item
    def get_item(self, Key):
        item = self.dados.get((Key['Artist'], Key['SongTitle']))
        return {'Item': item} if item else {}
    def delete_item(self, Key, ReturnValues):
        assert ReturnValues == 'ALL_OLD'
        item = self.dados.pop((Key['Artist'], Key['SongTitle']), None)
        return {'Attributes': item} if item else {}
    def scan(self, Limit, **kwargs): return {'Items': list(self.dados.values())[:Limit]}

class TestesMusicas(unittest.TestCase):
    def setUp(self): self.repo = RepositorioMusicas(TabelaFalsa())

    def test_cli_aguarda_tabela_antes_de_anunciar_disponibilidade(self):
        class TabelaAusente(Exception):
            pass

        class TabelaEmUso(Exception):
            pass

        for caso in ('existente', 'nova', 'criacao_concorrente'):
            with self.subTest(caso=caso), patch('principal.criar_recurso') as criar:
                recurso = criar.return_value
                recurso.meta.client.exceptions.ResourceNotFoundException = TabelaAusente
                recurso.meta.client.exceptions.ResourceInUseException = TabelaEmUso
                recurso.meta.client.list_tables.return_value = {
                    'TableNames': ['MusicTest'] if caso == 'existente' else [],
                }
                tabela = recurso.Table.return_value
                if caso != 'existente':
                    tabela.load.side_effect = TabelaAusente
                if caso == 'criacao_concorrente':
                    recurso.create_table.side_effect = TabelaEmUso
                saida = StringIO()

                def durante_espera():
                    self.assertEqual('', saida.getvalue())
                    tabela.load.assert_called_once_with()
                    self.assertEqual(caso != 'existente', recurso.create_table.called)

                tabela.wait_until_exists.side_effect = durante_espera
                with patch('sys.argv', ['principal.py', '--tabela', 'MusicTest', 'criar-tabela']), redirect_stdout(saida):
                    main()
                recurso.Table.assert_called_once_with('MusicTest')
                tabela.wait_until_exists.assert_called_once_with()
                self.assertEqual('Tabela disponível: MusicTest\n', saida.getvalue())
    def test_crud(self):
        self.repo.cadastrar('Elis', 'Exemplo', 'Disco')
        self.assertEqual('Disco', self.repo.consultar('Elis', 'Exemplo')['AlbumTitle'])
        self.assertEqual(1, len(self.repo.listar_pagina()['itens']))
        self.assertTrue(self.repo.excluir('Elis', 'Exemplo'))
        self.assertFalse(self.repo.excluir('Elis', 'Exemplo'))
        self.assertIsNone(self.repo.consultar('Elis', 'Exemplo'))
    def test_chaves_invalidas(self):
        with self.assertRaises(ErroValidacao): self.repo.cadastrar(' ', 'Exemplo')
    def test_cadastro_duplicado_nao_apaga_album_antigo(self):
        antigo = self.repo.cadastrar('Elis', 'Canção', 'Original')
        with self.assertRaisesRegex(ErroValidacao, 'já cadastrada'):
            self.repo.cadastrar('Elis', 'Canção', 'Substituto')
        self.assertEqual(antigo, self.repo.consultar('Elis', 'Canção'))
        self.assertEqual('Original', self.repo.consultar('Elis', 'Canção')['AlbumTitle'])

    def test_outro_artista_ou_titulo_pode_ter_registro_proprio(self):
        self.repo.cadastrar('Elis', 'Canção', 'Disco A')
        self.repo.cadastrar('Elis', 'Outra', 'Disco B')
        self.repo.cadastrar('Outro', 'Canção', 'Disco C')
        self.assertEqual(3, len(self.repo.listar_pagina()['itens']))

    def test_paginacao(self):
        with self.assertRaises(ErroValidacao): self.repo.listar_pagina(999)

    def test_cli_reutiliza_chave_da_primeira_pagina_sem_modificar_valores(self):
        chave = {'Artist': '  Elis', 'SongTitle': 'Canção'}
        seguinte = {'Artist': 'Outro', 'SongTitle': 'Outra faixa'}
        with patch('principal.criar_recurso') as recurso:
            tabela = recurso.return_value.Table.return_value
            tabela.scan.side_effect = [
                {'Items': [chave], 'LastEvaluatedKey': chave},
                {'Items': [seguinte]},
            ]
            with patch('sys.argv', ['principal.py', 'listar', '--limite', '1']), \
                    redirect_stdout(StringIO()) as saida:
                main()
            primeira = json.loads(saida.getvalue())
            self.assertEqual(chave, primeira['proxima_chave'])
            argumentos = ['principal.py', 'listar', '--limite', '1',
                          '--chave-continuacao', json.dumps(primeira['proxima_chave'])]
            with patch('sys.argv', argumentos), redirect_stdout(StringIO()) as saida:
                main()
            self.assertEqual({'itens': [seguinte], 'proxima_chave': None}, json.loads(saida.getvalue()))
            self.assertEqual(2, tabela.scan.call_count)
            tabela.scan.assert_called_with(Limit=1, ExclusiveStartKey=chave)

    def test_cli_recusa_chave_invalida_antes_de_criar_recurso(self):
        for texto in ('{', 'null', '[]', '{"Artist":"Elis"}',
                      '{"Artist":"Elis","SongTitle":42}',
                      '{"Artist":"Elis","SongTitle":""}',
                      '{"Artist":"Elis","SongTitle":"Faixa","Extra":"x"}'):
            with self.subTest(texto=texto), patch('principal.criar_recurso') as recurso, patch(
                'sys.argv', ['principal.py', 'listar', '--chave-continuacao', texto]
            ), redirect_stderr(StringIO()) as saida:
                with self.assertRaises(SystemExit) as erro:
                    main()
                self.assertEqual(2, erro.exception.code)
                self.assertIn('Artist e SongTitle', saida.getvalue())
                recurso.assert_not_called()

    def test_validacoes_de_tipos_e_limites(self):
        for artista, titulo in [(None, 'Faixa'), (42, 'Faixa'), ('Artista', None)]:
            with self.subTest(artista=artista, titulo=titulo):
                with self.assertRaises(ErroValidacao):
                    self.repo.cadastrar(artista, titulo)
        for album in [None, 'x' * 201]:
            with self.subTest(album=album):
                with self.assertRaises(ErroValidacao):
                    self.repo.cadastrar('Artista', 'Faixa', album)
        for limite in [True, -1, 101, '20']:
            with self.subTest(limite=limite):
                with self.assertRaises(ErroValidacao):
                    self.repo.listar_pagina(limite)
