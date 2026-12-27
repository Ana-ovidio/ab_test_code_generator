"""Regressão de ponta a ponta: os três programas antigos e a CLI nova, com as mesmas sementes e poucas réplicas.

Os arquivos de resultados (JSON, CSV), as tabelas (.tex) e as previsões devem coincidir campo a campo, exceto o
tempo de execução ("segundos"). Os números de réplicas são os de PERFIL_DE_TESTE (tests/conftest.py).
"""
import json
import subprocess
import sys

import pytest
from conftest import PERFIL_DE_TESTE

pytestmark = pytest.mark.lento


def _replicas():
    valores = {}
    for linha in PERFIL_DE_TESTE.splitlines()[1:]:
        chave, valor = (parte.strip() for parte in linha.split("="))
        valores[chave] = valor
    return valores


@pytest.fixture(scope="module")
def saida_legado(raiz, tmp_path_factory):
    """Roda parte3_simulacao.py, parte3_restricoes.py e parte3_figuras.py (sem alterá-los) em pasta limpa."""
    pasta = tmp_path_factory.mktemp("saida_legado")
    reps, programas = _replicas(), raiz / "legado" / "parte3"
    comandos = [
        ["parte3_simulacao.py", "--reps", reps["simulacao_replicas"], "--reps-emv", reps["simulacao_replicas_emv"],
         "--reps-grafo", reps["simulacao_replicas_grafo"], "--saida", str(pasta / "resultados"), "--processos", "2"],
        ["parte3_restricoes.py", "--reps", reps["restricoes_replicas"], "--reps-emv-cal",
         reps["restricoes_replicas_emv_calibracao"], "--reps-emv", reps["restricoes_replicas_emv"], "--saida",
         str(pasta / "resultados"), "--processos", "2"],
        ["parte3_figuras.py", "--resultados", str(pasta / "resultados"), "--saida", str(pasta / "figuras"),
         "--tabelas", str(pasta / "tabelas")]]
    for comando in comandos:
        processo = subprocess.run([sys.executable, str(programas / comando[0])] + comando[1:], capture_output=True,
                                  text=True, cwd=pasta)
        assert processo.returncode == 0, processo.stderr[-2000:]
    return pasta


def _sem_tempo(caminho):
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    dados.pop("segundos", None)
    return dados


@pytest.mark.parametrize("arquivo", ["parte3_simulacao.json", "parte3_restricoes.json", "parte3_previsto.json"])
def test_json_igual_ao_do_legado(arquivo, saida_cli, saida_legado):
    assert _sem_tempo(saida_cli / "resultados" / arquivo) == _sem_tempo(saida_legado / "resultados" / arquivo)


def test_csv_igual_ao_do_legado(saida_cli, saida_legado):
    assert ((saida_cli / "resultados" / "parte3_simulacao.csv").read_text("utf8")
            == (saida_legado / "resultados" / "parte3_simulacao.csv").read_text("utf8"))


@pytest.mark.parametrize("arquivo", ["tab_3_fronteira.tex", "tab_3_simulacao.tex", "tab_3_restricoes_fronteira.tex",
                                     "tab_3_restricoes_cenarios.tex"])
def test_tabela_igual_a_do_legado(arquivo, saida_cli, saida_legado):
    assert (saida_cli / "tabelas" / arquivo).read_text("utf8") == (saida_legado / "tabelas" / arquivo).read_text("utf8")


def test_mesmas_figuras_do_legado(saida_cli, saida_legado):
    antigas = sorted(c.name for c in (saida_legado / "figuras").glob("*.pdf"))
    novas = sorted(c.name for c in (saida_cli / "figuras").glob("*.pdf"))
    assert len(antigas) == 7
    assert set(antigas) <= set(novas)
    assert set(novas) - set(antigas) == {"fig_3_1_procedimento.pdf", "fig_3_5_algoritmo.pdf"}
