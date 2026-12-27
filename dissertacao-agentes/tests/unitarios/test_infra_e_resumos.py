"""Infraestrutura (configuração, sementes, paralelismo, manifesto) e resumos da simulação (PRG3-07)."""
import json
import math

import numpy as np
import pytest

from abssm.infra import registro
from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.infra.paralelo import Mapeador
from abssm.infra.relatorio import manifestos, tabela_de_execucao
from abssm.infra.sementes import sequencias_filhas
from abssm.parte3 import resumos, simulacao
from abssm.parte3.parametros import carrega_parametros


def test_valores_de_planejamento_sao_os_do_legado(par):
    """Os valores de configs/parte3.toml são as constantes do código antigo (mesmos valores, fora do código)."""
    import parte3_restricoes as legado_restricoes
    import parte3_simulacao as legado

    modelo, teste, variavel, grafo, otim = par.modelo, par.teste, par.efeito_variavel, par.grafo, par.otimizacao
    assert (modelo.desvio_erro, modelo.desvios_base, modelo.nivel_inicial, modelo.inclinacao_inicial) == (
        legado.SIGMA, legado.SIG_BASE, legado.MU1, legado.NU1)
    assert list(modelo.padrao_semanal) == list(legado.SAZ)
    assert (teste.delta, teste.alfa, teste.poder, teste.valor_critico_normal) == (
        legado.DELTA, legado.ALFA, legado.PODER, legado.Z_CRIT)
    assert (variavel.phi, variavel.desvio_choque, variavel.desvio_novidade) == (legado.PHI, legado.SIG_XI, legado.D0)
    assert (grafo.regioes, grafo.tamanho_regiao, grafo.efeito_direto, grafo.efeito_vizinhanca) == (
        legado.R_REG, legado.M_REG, legado.TAU_D, legado.TAU_V)
    assert (otim.n_min, otim.n_max, otim.passo, otim.custo_unidade, otim.custo_periodo, list(otim.duracoes)) == (
        legado_restricoes.N_MIN, legado_restricoes.N_MAX, legado_restricoes.PASSO, legado_restricoes.C_U,
        legado_restricoes.C_D, legado_restricoes.TS)
    assert modelo.variancia_inicial_difusa == 1e7 and modelo.periodo_sazonal == 7
    # constantes que só o código antigo fixa e que saíram do código (P3-VAL-002, P3-REV-009)
    assert par.restricoes.limite_da_taxa_observada == 1e-3            # parte3_restricoes.py:211
    figuras = par.figuras
    assert (figuras.expoentes_do_total_no_painel_a, figuras.pontos_do_total_no_painel_a) == ((3.0, 5.0), 80)
    assert (figuras.expoentes_de_n_no_painel_b, figuras.pontos_de_n_no_painel_b) == ((2.0, 4.3), 40)
    assert (figuras.faixa_de_kappa_min, figuras.pontos_de_kappa_min) == ((0.3, 1.0), 100)
    # valores da linha 4696 do texto, todos na configuração (P3-REV-010)
    conf = par.conferencias
    assert (conf.quantil_da_margem, conf.quantil_calibracao, conf.replicas_da_margem) == (0.975, 0.98, 10000)
    from abssm.nucleo import kalman
    assert kalman.VEROSSIMILHANCA_INVALIDA == -1e10                   # parte3_simulacao.py:70
    reps = par.replicas
    assert (reps.simulacao_replicas, reps.simulacao_replicas_emv, reps.simulacao_replicas_grafo) == (10000, 800, 4000)
    assert (reps.restricoes_replicas, reps.restricoes_replicas_emv_calibracao, reps.restricoes_replicas_emv) == (
        10000, 2000, 1000)


@pytest.mark.parametrize("troca, mensagem", [
    ("desvio_erro = 1.5", "desvio_erro = -1.0"), ("phi = 0.7 ", "phi = 1.2 "),
    ("n_min = 20 ", "n_min = 9000 "), ("padrao_semanal = [-0.8,", "padrao_semanal = [0.8,"),
    ("passo = 2 ", "passso = 2 "), ("fracao_tratada = 0.5 ", "fracao_tratada = 0.6 "),
    ("limite_da_taxa_observada = 1e-3", "limite_da_taxa_observada = 0.7"),
    ("pontos_de_kappa_min = 100", "pontos_de_kappa_min = 1"),
    ("quantil_da_margem = 0.975", "quantil_da_margem = 1.96")])
def test_configuracao_invalida_tem_mensagem_clara(troca, mensagem, raiz, tmp_path):
    texto = (raiz / "configs" / "parte3.toml").read_text(encoding="utf-8")
    assert troca in texto
    caminho = tmp_path / "parte3.toml"
    caminho.write_text(texto.replace(troca, mensagem), encoding="utf-8")
    with pytest.raises(ErroDeConfiguracao) as erro:
        carrega_parametros("rapido", caminho)
    assert str(caminho) in str(erro.value)


def test_perfil_desconhecido_e_arquivo_ausente(tmp_path):
    with pytest.raises(ErroDeConfiguracao, match="perfil desconhecido"):
        carrega_parametros("medio")
    with pytest.raises(ErroDeConfiguracao, match="não encontrado"):
        carrega_parametros("rapido", tmp_path / "nao_existe.toml")


def test_filhas_criadas_de_uma_vez_sao_as_de_spawn_sucessivos():
    raiz = np.random.SeedSequence(20261208)
    for filha in sequencias_filhas(20261208, 20):
        assert list(filha.generate_state(4)) == list(raiz.spawn(1)[0].generate_state(4))


def _quadrado_da_semente(semente):
    return float(np.random.default_rng(semente).normal()) ** 2


def test_mesmo_resultado_com_qualquer_numero_de_processos(par):
    sementes = list(range(40))
    with Mapeador(1) as em_serie:
        esperado = em_serie(_quadrado_da_semente, sementes, 7)
    with Mapeador(2) as em_paralelo:
        assert em_paralelo(_quadrado_da_semente, sementes, 7) == esperado
    plano = simulacao.plano_das_formulas(par)
    cenario = simulacao.cenarios_da_comparacao(plano, par)[3]
    with Mapeador(2) as em_paralelo:
        assert em_paralelo(cenario.funcao, sementes[:12], 5) == [cenario.funcao(s) for s in sementes[:12]]


def test_manifesto_e_log(tmp_path):
    with registro.Execucao(tmp_path, "parte3", "teste", "rapido", dict(processos=1), dict(a=1)) as execucao:
        execucao.registra_sementes(simulacao=123)
        execucao.registra_replicas(sem_grafo=10)
        arquivo = tmp_path / "saida.txt"
        arquivo.write_text("x", encoding="utf-8")
        execucao.registra_arquivo(arquivo)
    manifesto = json.loads((tmp_path / "parte3" / "teste" / "manifesto.json").read_text(encoding="utf-8"))
    for campo in ("comando", "argumentos", "perfil", "configuracao", "sementes", "replicas", "inicio", "fim",
                  "duracao_segundos", "maquina", "versao_do_codigo", "arquivos", "situacao"):
        assert campo in manifesto
    assert manifesto["sementes"] == {"simulacao": 123} and manifesto["replicas"] == {"sem_grafo": 10}
    assert set(manifesto["maquina"]) == {"sistema", "arquitetura", "processador", "nucleos", "memoria_gb", "python",
                                         "pacotes"}
    assert {"numpy", "scipy", "matplotlib"} <= set(manifesto["maquina"]["pacotes"])
    assert len(manifesto["arquivos"][0]["sha256"]) == 64
    assert "início da etapa" in (tmp_path / "parte3" / "teste" / "execucao.log").read_text(encoding="utf-8")
    tabela = tabela_de_execucao(manifestos([tmp_path]))
    assert "| parte3 | teste | rapido | concluida |" in tabela and "sem_grafo = 10" in tabela
    assert "Observações" in tabela
    assert (manifesto["retomadas"], manifesto["inicio_da_primeira_execucao"]) == (0, manifesto["inicio"])
    assert manifesto["duracao_acumulada_segundos"] == manifesto["duracao_segundos"]
    assert manifesto["arquivo_de_configuracao"] is None


def test_manifesto_de_execucao_retomada_soma_o_tempo(tmp_path):
    """P3-REV-001: duração acumulada, início da primeira chamada e contagem de retomadas no manifesto e na tabela."""
    with registro.Execucao(tmp_path, "parte3", "longa", "completo", dict(processos=8), {}) as primeira:
        assert primeira.manifesto_anterior is None
        primeira.registra_observacao("nota | com barra")
    with registro.Execucao(tmp_path, "parte3", "longa", "completo", dict(processos=8), {},
                           arquivo_de_configuracao=tmp_path / "x.toml") as segunda:
        assert segunda.manifesto_anterior["etapa"] == "longa"          # lido antes de ser regravado
        segunda.registra_retomada("2026-01-01T00:00:00-03:00", 7200.0, 2)
        tempo = segunda.tempo_acumulado()
    assert tempo["inicio_da_primeira_execucao"] == "2026-01-01T00:00:00-03:00" and tempo["retomadas"] == 3
    assert tempo["segundos_acumulados"] >= 7200.0
    manifesto = json.loads((tmp_path / "parte3" / "longa" / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["retomadas"] == 3 and manifesto["inicio_da_primeira_execucao"] == "2026-01-01T00:00:00-03:00"
    assert manifesto["duracao_acumulada_segundos"] == pytest.approx(7200.0 + manifesto["duracao_segundos"], abs=0.01)
    assert manifesto["arquivo_de_configuracao"] == "x.toml"
    linha = next(l for l in tabela_de_execucao(manifestos([tmp_path])).splitlines() if "| longa |" in l)
    assert "| 2026-01-01T00:00:00-03:00 |" in linha and "| 2 h 00 min 0" in linha
    assert "execução retomada 3 vez(es)" in linha
    with registro.Execucao(tmp_path, "parte3", "longa", "completo", {}, {}) as terceira:
        terceira.registra_retomada(None, 10.0, 0)               # início desconhecido: observação e início desta chamada
    manifesto = json.loads((tmp_path / "parte3" / "longa" / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["inicio_da_primeira_execucao"] == manifesto["inicio"]
    assert any("sem o início" in observacao for observacao in manifesto["observacoes"])


def test_tabela_de_execucao_aceita_manifesto_sem_os_campos_de_retomada(tmp_path):
    """Manifestos gravados antes dos campos de retomada continuam legíveis (duração da própria chamada)."""
    with registro.Execucao(tmp_path, "parte3", "antiga", "rapido", {}, {}):
        pass
    caminho = tmp_path / "parte3" / "antiga" / "manifesto.json"
    manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    for campo in ("retomadas", "inicio_da_primeira_execucao", "duracao_acumulada_segundos", "arquivo_de_configuracao"):
        manifesto.pop(campo)
    caminho.write_text(json.dumps(manifesto), encoding="utf-8")
    assert "| parte3 | antiga | rapido | concluida |" in tabela_de_execucao(manifestos([tmp_path]))


def test_manifesto_registra_erro(tmp_path):
    with pytest.raises(RuntimeError):
        with registro.Execucao(tmp_path, "parte3", "falha", "rapido", {}, {}):
            raise RuntimeError("quebrou")
    manifesto = json.loads((tmp_path / "parte3" / "falha" / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["situacao"].startswith("erro: RuntimeError")


# ----------------------------------------------------------------------------- resumos (PRG3-07)
def _taxa(valor, reps=100):
    return dict(taxa=valor, ep=math.sqrt(valor * (1 - valor) / reps), reps=reps)


def test_taxas_condicionais_da_emv():
    """Dentro: conjunta/fração; fora: (total - conjunta)/(1 - fração) (contexto/dissertacao_AnaOvidio.md:4982)."""
    cenario = dict(m3_var_emv=_taxa(0.16), emv_convergiu=_taxa(0.99), emv_sigxi_nulo=_taxa(0.36),
                   m3_var_emv_e_sigxi_nulo=_taxa(0.1008), est_phi=dict(media=0.35, ep=0.01, reps=100))
    simulacao_sintetica = dict(cenarios={nome: cenario for nome in ("var_flut_H0_emv", "var_flut_H1_emv",
                                                                    "var_novid_H0_emv", "var_novid_H1_emv")})
    resumo = resumos.resumo_da_emv(simulacao_sintetica)
    # P3-MAT-001: a variante principal é escolha declarada (E3-07-02), e o próprio arquivo diz isso
    assert resumo["variante_principal"] == "sem_efeito"
    assert "E3-07-02" in resumo["criterio_da_variante_principal"]
    assert "L3-M-008" in resumo["criterio_da_variante_principal"]
    assert set(resumo["variantes"]["sem_novidade"]) == {"sem_efeito", "com_efeito", "reunidas"}
    assert resumo["convergencia"] == dict(minimo=0.99, maximo=0.99)
    diagnostico = resumos.diagnosticos_da_emv(cenario)
    assert diagnostico["taxa_dentro_de_sigma_xi_nulo"] == pytest.approx(0.28)
    assert diagnostico["taxa_fora_de_sigma_xi_nulo"] == pytest.approx((0.16 - 0.1008) / 0.64)
    assert (diagnostico["convergencia"], diagnostico["media_de_phi"]) == (0.99, 0.35)
    sem_nulos = dict(cenario, emv_sigxi_nulo=_taxa(0.0), m3_var_emv_e_sigxi_nulo=_taxa(0.0))
    assert resumos.diagnosticos_da_emv(sem_nulos)["taxa_dentro_de_sigma_xi_nulo"] is None


def test_resumo_das_fronteiras_sintetico():
    def registro_aceito(T, n0, n, c, erro0, ls, li):
        return dict(T=T, inicial=[n0, T], aceito=True, n=n, T_final=T, c=c, erro_inicial=[erro0, 0.002],
                    poder_inicial=[0.80, 0.004], erro_ls=ls, poder_li=li, custo=n * T + 200 * T,
                    passos=[dict(n=n, T=T, c=c)])

    restricoes = dict(fronteira=dict(
        constante=[registro_aceito(7, 1010, 1120, 2.03, 0.047, 0.039, 0.812), registro_aceito(14, 506, 576, 2.07, 0.056, 0.048, 0.824)],
        variavel=[dict(T=7, inicial=None, aceito=False, passos=[], motivo="fórmulas: poder não atingido"),
                  registro_aceito(21, 1680, 2700, 2.05, 0.050, 0.040, 0.815)]), cenarios={})
    resumo = resumos.resumo_das_fronteiras(restricoes, 1.96, 0.05)
    constante = resumo["por_fronteira"]["constante"]
    assert constante["acrescimo_de_n"]["minimo"] == pytest.approx(1120 / 1010 - 1)
    assert constante["total_de_unidades"] == dict(minimo=7840, maximo=8064, media=7952.0, quantidade=2)
    assert constante["menor_custo"] == dict(T=7, n=1120, custo=1120 * 7 + 1400)
    assert constante["erros_iniciais_com_intervalo_acima_de_alfa"] == [14]
    assert resumo["por_fronteira"]["variavel"]["duracoes_com_partida"] == [21]
    reunidas = resumo["reunidas"]
    assert (reunidas["pontos_de_partida"], reunidas["intervalos_do_erro_acima_de_alfa"]) == (3, 1)
    assert reunidas["valor_critico"]["media"] == pytest.approx((2.03 + 2.07 + 2.05) / 3)
    assert reunidas["aceitos_na_primeira_verificacao"] == 3


def test_poderes_planejados_no_intervalo_sintetico():
    from abssm.parte3.comparacao import LINHAS_DA_TABELA

    cenarios, previsto = {}, {}
    for linha in LINHAS_DA_TABELA:
        cenario, chave = linha.com_efeito
        cenarios.setdefault(cenario, {})[chave] = _taxa(0.80, 10000)
        if linha.previsao:
            previsto[linha.previsao] = 0.80
    previsto["viz_m5"], previsto["viz_m20"] = 0.90, 0.70
    resumo = resumos.poderes_planejados_no_intervalo(dict(cenarios=cenarios), previsto, 1.96)
    assert (resumo["total"], resumo["no_intervalo"]) == (12, 10)       # "doze ... com hiperparâmetros conhecidos"
    assert resumo["fora_do_intervalo"] == ["grafo_H1_viz/global_m5", "grafo_H1_viz/global_m20"]
