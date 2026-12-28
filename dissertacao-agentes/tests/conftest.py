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


# ----------------------------------------------------------------------------- Parte 1
import importlib.util  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402

from abssm.parte1 import filtro as filtro_parte1  # noqa: E402
from abssm.parte1.parametros import carrega_parametros as carrega_parametros_parte1  # noqa: E402

CONFIG_PARTE1 = RAIZ / "configs" / "parte1.toml"
LEGADO_PARTE1 = RAIZ / "legado" / "parte1"


def _importa_sem_gravar(nome, caminho):
    """Importa um módulo pelo caminho do arquivo sem gravar __pycache__ ao lado dele (legado/ não é alterado)."""
    gravava = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        especificacao = importlib.util.spec_from_file_location(nome, caminho)
        modulo = importlib.util.module_from_spec(especificacao)
        especificacao.loader.exec_module(modulo)
    finally:
        sys.dont_write_bytecode = gravava
    return modulo


@pytest.fixture(scope="session")
def par1():
    """Parâmetros da Parte 1 no perfil completo (repetições do texto; nenhuma simulação completa é rodada)."""
    return carrega_parametros_parte1("completo", CONFIG_PARTE1)


@pytest.fixture(scope="session")
def legado_exemplos():
    """legado/parte1/exemplos_numericos.py, importado sem alterar a pasta."""
    return _importa_sem_gravar("legado_parte1_exemplos_numericos", LEGADO_PARTE1 / "exemplos_numericos.py")


@pytest.fixture(scope="session")
def legado_kalman():
    """legado/parte1/exemplo_kalman.py, importado sem alterar a pasta (main() não é chamada: ela grava figuras)."""
    return _importa_sem_gravar("legado_parte1_exemplo_kalman", LEGADO_PARTE1 / "exemplo_kalman.py")


@pytest.fixture(scope="session")
def filtro_c(par1):
    """Núcleo do filtro em C; o teste é pulado se esta máquina não tem o compilador da configuração."""
    if not filtro_parte1.compilador_disponivel(par1.filtro):
        pytest.skip(f"compilador {par1.filtro.compilador!r} indisponível: núcleo em C não testado")
    return filtro_parte1.cria_filtro(par1.filtro)


@pytest.fixture(scope="session")
def legado_sim(tmp_path_factory, filtro_c):
    """legado/parte1/sim_cap1.py importado de uma cópia.

    O programa antigo compila kf.c e grava kf.so ao lado de si mesmo ao ser importado
    (legado/parte1/sim_cap1.py:7-10); para não criar arquivo em legado/, os testes importam uma cópia de
    sim_cap1.py e kf.c feita em pasta temporária. Depende do compilador (fixture filtro_c).
    """
    pasta = tmp_path_factory.mktemp("legado_parte1")
    for nome in ("sim_cap1.py", "kf.c"):
        shutil.copy(LEGADO_PARTE1 / nome, pasta / nome)
    return _importa_sem_gravar("legado_parte1_sim_cap1", pasta / "sim_cap1.py")


@pytest.fixture(scope="session")
def guardados_parte1():
    """Os quatro CSV guardados do código antigo, lidos por abssm.infra.tabular.le_csv."""
    from abssm.infra.tabular import le_csv
    from abssm.parte1.etapas import ARQUIVOS_GUARDADOS

    return {bloco: le_csv(LEGADO_PARTE1 / nome) for bloco, nome in ARQUIVOS_GUARDADOS.items()}


# Perfil e pontos sorteados dos testes de fumaça da Parte 1: o mínimo para testar o encadeamento.
PERFIL_DE_TESTE_PARTE1 = """[perfis.rapido]
repeticoes_dinamicas = 1
repeticoes_constantes = 2
repeticoes_ee_novidade = 1
repeticoes_da_checagem = 1
repeticoes_da_sensibilidade = 1
fonte_dos_resultados = "simulacao"
"""
PONTOS_DE_TESTE_PARTE1 = {"pontos_sorteados_m3 = 16": "pontos_sorteados_m3 = 1",
                          "pontos_sorteados_tau_constante = 4": "pontos_sorteados_tau_constante = 1",
                          "pontos_sorteados_da_checagem = 48": "pontos_sorteados_da_checagem = 2"}


@pytest.fixture(scope="session")
def config_de_teste_parte1(tmp_path_factory):
    """Cópia de configs/parte1.toml com pouquíssimas repetições e pontos sorteados no perfil rápido."""
    texto = CONFIG_PARTE1.read_text(encoding="utf-8")
    for antigo, novo in PONTOS_DE_TESTE_PARTE1.items():
        assert antigo in texto
        texto = texto.replace(antigo, novo)
    inicio = texto.index("[perfis.rapido]")
    caminho = tmp_path_factory.mktemp("config_parte1") / "parte1.toml"
    caminho.write_text(texto[:inicio] + PERFIL_DE_TESTE_PARTE1, encoding="utf-8")
    return caminho


@pytest.fixture(scope="session")
def saida_cli_parte1(config_de_teste_parte1, tmp_path_factory, filtro_c):
    """Roda `python -m abssm parte1 tudo` no perfil rápido de teste, com dois processos, em pasta limpa."""
    from abssm.cli import principal

    pasta = tmp_path_factory.mktemp("saida_cli_parte1")
    principal(["parte1", "tudo", "--perfil", "rapido", "--config", str(config_de_teste_parte1), "--resultados",
               str(pasta / "resultados"), "--figuras", str(pasta / "figuras"), "--tabelas", str(pasta / "tabelas"),
               "--processos", "2"])
    return pasta


@pytest.fixture(scope="session")
def saida_guardados_parte1(tmp_path_factory):
    """Roda `python -m abssm parte1 tudo --perfil completo` a partir dos resultados guardados (sem simular)."""
    from abssm.cli import principal

    pasta = tmp_path_factory.mktemp("saida_guardados_parte1")
    principal(["parte1", "tudo", "--perfil", "completo", "--resultados", str(pasta / "resultados"), "--figuras",
               str(pasta / "figuras"), "--tabelas", str(pasta / "tabelas"), "--docs", str(pasta / "docs")])
    return pasta
