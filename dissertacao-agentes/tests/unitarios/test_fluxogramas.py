"""Fluxogramas (PRG3-08): textos, cores e determinismo (especificação, Seção 7, itens 24 a 26).

Não há número a comparar. Os textos esperados abaixo foram transcritos de contexto/dissertacao_AnaOvidio.md
(linhas 4266-4294 e 4656-4692), em texto simples; a comparação ignora a notação matemática e as quebras de linha.
"""
import re

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_rgb

from abssm.figuras import estilo, fluxogramas

TEXTOS_3_1 = [  # linhas 4266-4294
    "1. Entradas: δ, α, 1 − β e parâmetros de planejamento",
    "2. Variância do efeito, V(n, T), pela recursão do filtro",
    "3. Poder e efeito mínimo detectável",
    "4. Problema: minimizar J(n, T) com erro tipo I ≤ α e poder ≥ 1 − β",
    "5. Ponto de partida pelas fórmulas: enumeração em T e bisseção em n",
    "6. Simulação: calibra o valor crítico c e verifica as duas restrições",
    "7. Saída: n∗, T∗ e c∗",
    "Com interferência: alvo passa ao efeito global; grafo conhecido ou candidato",
    "aceito",
    "não aceito: aumenta n ou T",
]
TEXTOS_3_5 = [  # linhas 4656-4692
    "Entradas: δ, α, 1 − β, duração T e parâmetros de planejamento",
    "a) Ponto de partida: n(0) = n∗(T) pelas expressões analíticas, com c = z1−α/2",
    "b) Calibração: R réplicas sem efeito; c passa a ser o quantil 1 − αc de |Z|, no mínimo z1−α/2",
    "c) Atualização: menor n com poder analítico de pelo menos 1 − βc para o valor crítico c",
    "d) Verificação: R réplicas novas, sem efeito e com efeito; calculam-se α+R e Poder−R",
    "α+R ≤ α?",
    "Poder−R ≥ 1 − β?",
    "Desenho aceito na duração T: (n, T, c)",
    "Repete-se para cada T ∈ T e escolhe-se o desenho aceito de menor custo",
    "Aumenta n (ou T, se n é fixo)",
    "Duração T inviável",
    "sim", "sim", "não", "recalibra", "não", "repete a verificação",
    "se n > nmax ou após oito verificações",
]
SIMBOLOS = {r"\delta": "δ", r"\alpha": "α", r"\beta": "β", r"\leq": "≤", r"\geq": "≥", r"\in": "∈", r"\max": "max",
            "*": "∗", "-": "−"}


def _simples(texto):
    """Tira a notação matemática do Matplotlib e os espaços, para comparar com o texto exportado."""
    texto = texto.replace("\n", " ")
    texto = re.sub(r"\\widehat\{\\mathrm\{Poder\}\}", "Poder", texto)
    texto = re.sub(r"\\hat\{\\alpha\}", "α", texto)
    texto = re.sub(r"\\mathcal\{T\}", "T", texto)
    for comando, simbolo in SIMBOLOS.items():
        texto = texto.replace(comando, simbolo)
    return re.sub(r"[\s${}^_]", "", texto)


def _esperado(texto):
    return re.sub(r"\s", "", texto.replace("-", "−"))


@pytest.fixture(scope="module")
def textos():
    return fluxogramas.carrega_textos()


@pytest.fixture()
def figuras(textos):
    estilo.aplica_estilo()
    criadas = fluxogramas.fluxogramas(textos)
    yield criadas
    for figura in criadas.values():
        plt.close(figura)


def _textos_da_figura(figura):
    """Textos da figura; as setas são anotações de texto vazio e ficam de fora."""
    return sorted(_simples(texto.get_text()) for texto in figura.axes[0].texts if texto.get_text())


def test_figura_3_1_tem_cada_texto_uma_vez(figuras):
    """Item 24: cada texto das linhas 4266-4294 aparece exatamente uma vez."""
    assert _textos_da_figura(figuras["fig_3_1_procedimento"]) == sorted(_esperado(t) for t in TEXTOS_3_1)


def test_figura_3_5_tem_cada_texto_uma_vez(figuras):
    """Item 24: cada texto das linhas 4656-4692 aparece uma vez ("sim" e "não", duas vezes cada)."""
    assert _textos_da_figura(figuras["fig_3_5_algoritmo"]) == sorted(_esperado(t) for t in TEXTOS_3_5)


def _cor_da_caixa(figura, identificador):
    caixa = next(p for p in figura.axes[0].patches if p.get_gid() == identificador)
    return tuple(round(c, 6) for c in caixa.get_facecolor()[:3]), tuple(round(c, 6) for c in caixa.get_edgecolor()[:3])


def test_cores_da_figura_3_5(figuras):
    """Item 25: a) e c) na cor das expressões analíticas (lilás); b) e d) na da simulação (laranja) (linha 4694)."""
    figura = figuras["fig_3_5_algoritmo"]
    lilas = tuple(round(c, 6) for c in fluxogramas.cor_clara(estilo.ROXO))
    laranja = tuple(round(c, 6) for c in fluxogramas.cor_clara(estilo.LARANJA))
    roxo, laranja_borda = (tuple(round(c, 6) for c in to_rgb(cor)) for cor in (estilo.ROXO, estilo.LARANJA))
    assert _cor_da_caixa(figura, "etapa_a") == (lilas, roxo) and _cor_da_caixa(figura, "etapa_c") == (lilas, roxo)
    assert _cor_da_caixa(figura, "etapa_b") == (laranja, laranja_borda)
    assert _cor_da_caixa(figura, "etapa_d") == (laranja, laranja_borda)
    neutra = tuple(round(c, 6) for c in to_rgb(fluxogramas.COR_NEUTRA))
    for identificador in ("entradas", "decisao_erro", "decisao_poder", "aceito", "repete", "aumenta", "inviavel"):
        assert _cor_da_caixa(figura, identificador)[0] == neutra
    assert lilas != laranja != neutra


def test_figura_3_1_sem_cor_de_etapa(figuras):
    figura = figuras["fig_3_1_procedimento"]
    neutra = tuple(round(c, 6) for c in to_rgb(fluxogramas.COR_NEUTRA))
    assert all(_cor_da_caixa(figura, f"passo_{i}")[0] == neutra for i in range(1, 8))


def _posicoes(figura):
    eixo = figura.axes[0]
    return ([(t.get_text(), t.get_position()) for t in eixo.texts],
            [(p.get_gid(), p.get_path().vertices.tolist()) for p in eixo.patches if p.get_gid()],
            [(linha.get_xdata().tolist(), linha.get_ydata().tolist()) for linha in eixo.lines])


def test_fluxogramas_deterministicos_e_gravados_sem_resultados(textos, tmp_path):
    """Item 26: grava os dois PDF sem ler arquivos de resultados; mesmos objetos e posições em duas execuções."""
    estilo.aplica_estilo()
    primeira, segunda = fluxogramas.fluxogramas(textos), fluxogramas.fluxogramas(textos)
    assert sorted(primeira) == ["fig_3_1_procedimento", "fig_3_5_algoritmo"]
    for nome in primeira:
        assert _posicoes(primeira[nome]) == _posicoes(segunda[nome])
        caminho = estilo.grava_figura(primeira[nome], tmp_path / f"{nome}.pdf")
        assert caminho.stat().st_size > 1000 and caminho.read_bytes()[:4] == b"%PDF"
        plt.close(segunda[nome])


def test_quebra_de_linhas_nao_divide_formulas():
    texto = "calculam-se $\\hat{\\alpha}^{+}_{R}$ e $x + y$ agora"
    quebrado = fluxogramas.quebra_linhas(texto, 8)
    assert quebrado.replace("\n", " ") == texto
    assert all(linha.count("$") % 2 == 0 for linha in quebrado.split("\n"))


def test_configuracao_dos_fluxogramas_incompleta(tmp_path):
    from abssm.infra.configuracao import ErroDeConfiguracao

    caminho = tmp_path / "f.toml"
    caminho.write_text("[figura_3_1]\npassos = []\n[figura_3_5]\n", encoding="utf-8")
    with pytest.raises(ErroDeConfiguracao, match="faltam as chaves"):
        fluxogramas.carrega_textos(caminho)
