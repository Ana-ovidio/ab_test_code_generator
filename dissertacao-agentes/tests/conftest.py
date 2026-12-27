"""Recursos comuns dos testes.

Os módulos de legado/parte3 são importados pelo nome (a pasta entra no caminho de importação dos testes por
pyproject.toml, [tool.pytest.ini_options] pythonpath) e nunca são alterados.
"""
import json
from pathlib import Path

import pytest

from abssm.infra.paralelo import Mapeador
from abssm.parte3.parametros import carrega_parametros

RAIZ = Path(__file__).resolve().parents[1]
CONFIG = RAIZ / "configs" / "parte3.toml"

# réplicas dos testes: poucas, só para comparar com o código antigo e testar o encadeamento
PERFIL_DE_TESTE = """[perfis.rapido]
simulacao_replicas = 30
simulacao_replicas_emv = 3
simulacao_replicas_grafo = 6
restricoes_replicas = 300
restricoes_replicas_emv_calibracao = 6
restricoes_replicas_emv = 4
conferencias_sorteios_de_fracoes = 20
"""


class ConjuntoEmSerie:
    """Substitui multiprocessing.Pool nas chamadas ao código antigo: mesma interface de map, em série."""

    def map(self, funcao, itens, chunksize=None):
        return [funcao(item) for item in itens]


@pytest.fixture(scope="session")
def raiz():
    return RAIZ


@pytest.fixture(scope="session")
def config_de_teste(tmp_path_factory):
    """Cópia de configs/parte3.toml com o perfil rápido trocado por pouquíssimas réplicas."""
    texto = CONFIG.read_text(encoding="utf-8")
    inicio = texto.index("[perfis.rapido]")
    caminho = tmp_path_factory.mktemp("config") / "parte3.toml"
    caminho.write_text(texto[:inicio] + PERFIL_DE_TESTE, encoding="utf-8")
    return caminho


@pytest.fixture(scope="session")
def par():
    """Parâmetros do capítulo (perfil completo: réplicas do texto; nenhuma simulação é rodada com eles)."""
    return carrega_parametros("completo", CONFIG)


@pytest.fixture(scope="session")
def par_teste(config_de_teste):
    return carrega_parametros("rapido", config_de_teste)


@pytest.fixture(scope="session")
def serie():
    with Mapeador(1) as mapeia:
        yield mapeia


@pytest.fixture(scope="session")
def saida_cli(config_de_teste, tmp_path_factory):
    """Roda `python -m abssm parte3 tudo` no perfil rápido de teste, com dois processos, em pasta limpa."""
    from abssm.cli import principal

    pasta = tmp_path_factory.mktemp("saida_cli")
    principal(["parte3", "tudo", "--perfil", "rapido", "--config", str(config_de_teste), "--resultados",
               str(pasta / "resultados"), "--figuras", str(pasta / "figuras"), "--tabelas", str(pasta / "tabelas"),
               "--processos", "2"])
    return pasta


@pytest.fixture(scope="session")
def resultado_simulacao(saida_cli):
    """parte3_simulacao.json gravado pela CLI com as réplicas de teste."""
    return json.loads((saida_cli / "resultados" / "parte3_simulacao.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def resultado_restricoes(saida_cli):
    """parte3_restricoes.json gravado pela CLI com as réplicas de teste."""
    return json.loads((saida_cli / "resultados" / "parte3_restricoes.json").read_text(encoding="utf-8"))
