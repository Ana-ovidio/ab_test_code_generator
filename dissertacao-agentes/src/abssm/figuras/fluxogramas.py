"""Fluxogramas do Capítulo 3: Figura 3.1 (procedimento) e Figura 3.5 (algoritmo com restrições simuladas).

Inferido do texto (PRG3-08): não há cálculo. O texto determina os dizeres das caixas e dos rótulos
(contexto/dissertacao_AnaOvidio.md:4266-4294 e 4656-4692) e, na Figura 3.5, o sentido das cores (linha
4694: etapas em lilás usam as expressões analíticas; em laranja, a simulação). A disposição, as ligações
entre as caixas, os tons e as quebras de linha são escolhas registradas em
docs/escolhas_de_implementacao.md (o arquivo de contexto não traz a imagem; lacuna L3-M-010).
"""
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyBboxPatch, Polygon

from abssm.figuras.estilo import CINZA, FONTE_PEQUENA, LARANJA, ROXO
from abssm.infra.configuracao import exige_chaves, le_toml, secao

FRACAO_DE_BRANCO = 0.80          # preenchimento claro: mistura da cor com esta fração de branco (escolha)
COR_NEUTRA = "#F2F2F2"           # preenchimento das caixas sem cor de etapa (escolha)
FONTE_DO_FLUXOGRAMA = FONTE_PEQUENA
FONTE_DO_ROTULO = FONTE_PEQUENA - 0.5
FONTE_DA_FIGURA_3_1 = 6.2        # sete caixas em fila na largura da página pedem fonte menor (escolha)

CHAVES_3_1 = ("passos", "nota", "rotulo_aceito", "rotulo_nao_aceito")
CHAVES_3_5 = ("entradas", "etapa_a", "etapa_b", "etapa_c", "etapa_d", "decisao_erro", "decisao_poder", "aceito",
              "repete", "aumenta", "inviavel", "rotulo_sim_erro", "rotulo_sim_poder", "rotulo_nao_erro",
              "rotulo_recalibra", "rotulo_nao_poder", "rotulo_repete_verificacao", "rotulo_limite")


@dataclass(frozen=True)
class TextosDosFluxogramas:
    figura_3_1: dict
    figura_3_5: dict
    bruto: dict          # cópia do arquivo lido, para o manifesto
    arquivo: str         # caminho do arquivo lido, para o manifesto


def caminho_padrao_dos_textos():
    """configs/parte3_fluxogramas.toml na raiz do repositório."""
    return Path(__file__).resolve().parents[3] / "configs" / "parte3_fluxogramas.toml"


def carrega_textos(caminho=None):
    """Lê e valida os textos dos fluxogramas."""
    caminho = Path(caminho) if caminho else caminho_padrao_dos_textos()
    dados = le_toml(caminho)
    figura_3_1, figura_3_5 = secao(dados, "figura_3_1", str(caminho)), secao(dados, "figura_3_5", str(caminho))
    exige_chaves(figura_3_1, CHAVES_3_1, f"{caminho} [figura_3_1]")
    exige_chaves(figura_3_5, CHAVES_3_5, f"{caminho} [figura_3_5]")
    return TextosDosFluxogramas(figura_3_1=figura_3_1, figura_3_5=figura_3_5, bruto=dados, arquivo=str(caminho))


def cor_clara(cor):
    """Tom claro de uma cor: mistura com branco na fração FRACAO_DE_BRANCO."""
    return tuple(FRACAO_DE_BRANCO + (1 - FRACAO_DE_BRANCO) * componente for componente in to_rgb(cor))


def quebra_linhas(texto, largura):
    """Quebra o texto em linhas de até `largura` caracteres, sem dividir trechos entre cifrões (fórmulas).

    O comprimento de uma fórmula é contado sem os comandos, de forma aproximada (metade dos caracteres).
    """
    palavras, atual, dentro = [], "", False
    for caractere in texto:
        if caractere == "$":
            dentro = not dentro
        if caractere == " " and not dentro:
            palavras.append(atual)
            atual = ""
        else:
            atual += caractere
    palavras.append(atual)
    linhas, linha, tamanho = [], [], 0
    for palavra in palavras:
        comprimento = len(palavra) // 2 if "$" in palavra else len(palavra)
        if linha and tamanho + 1 + comprimento > largura:
            linhas.append(" ".join(linha))
            linha, tamanho = [], 0
        tamanho += comprimento + (1 if linha else 0)
        linha.append(palavra)
    linhas.append(" ".join(linha))
    return "\n".join(linhas)


def _caixa(eixo, identificador, centro, largura, altura, texto, preenchimento, borda, largura_do_texto,
           tracejada=False, fonte=None):
    x, y = centro
    caixa = FancyBboxPatch((x - largura / 2, y - altura / 2), largura, altura, boxstyle="round,pad=0,rounding_size=0.04",
                           facecolor=preenchimento, edgecolor=borda, linewidth=0.8,
                           linestyle="--" if tracejada else "-")
    caixa.set_gid(identificador)
    eixo.add_patch(caixa)
    eixo.text(x, y, quebra_linhas(texto, largura_do_texto), ha="center", va="center",
              fontsize=fonte or FONTE_DO_FLUXOGRAMA, gid="texto_" + identificador, linespacing=1.15)


def _losango(eixo, identificador, centro, largura, altura, texto):
    x, y = centro
    losango = Polygon([(x - largura / 2, y), (x, y + altura / 2), (x + largura / 2, y), (x, y - altura / 2)],
                      closed=True, facecolor=COR_NEUTRA, edgecolor=CINZA, linewidth=0.8)
    losango.set_gid(identificador)
    eixo.add_patch(losango)
    eixo.text(x, y, texto, ha="center", va="center", fontsize=FONTE_DO_FLUXOGRAMA, gid="texto_" + identificador)


def _seta(eixo, pontos):
    """Linha quebrada pelos pontos, com ponta de seta no último."""
    for inicio, fim in zip(pontos[:-2], pontos[1:-1]):
        eixo.plot([inicio[0], fim[0]], [inicio[1], fim[1]], color=CINZA, lw=0.8, solid_capstyle="round")
    eixo.annotate("", xy=pontos[-1], xytext=pontos[-2],
                  arrowprops=dict(arrowstyle="-|>", color=CINZA, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))


def _rotulo(eixo, identificador, posicao, texto, alinhamento="center", vertical="center"):
    eixo.text(posicao[0], posicao[1], texto, ha=alinhamento, va=vertical, fontsize=FONTE_DO_ROTULO, color=CINZA,
              gid="rotulo_" + identificador)


def _eixo_em_polegadas(largura, altura):
    figura, eixo = plt.subplots(figsize=(largura, altura))
    figura.subplots_adjust(left=0, right=1, bottom=0, top=1)
    eixo.set_xlim(0, largura)
    eixo.set_ylim(0, altura)
    eixo.set_aspect("equal")
    eixo.axis("off")
    return figura, eixo


def fig_procedimento(textos):
    """Figura 3.1: procedimento de dimensionamento em sete passos (contexto/dissertacao_AnaOvidio.md:4266-4296).

    Sete caixas numeradas em fila, ligadas na ordem 1 a 7; "aceito" na seta do passo 6 para o 7; "não aceito:
    aumenta n ou T" em uma seta que sai do passo 6 e volta a ele; nota de interferência em caixa tracejada,
    sem seta. Todas as caixas são neutras (a legenda não fala em cor). As ligações são escolha.
    """
    dados = textos.figura_3_1
    largura_figura, altura_figura = 6.5, 2.45
    figura, eixo = _eixo_em_polegadas(largura_figura, altura_figura)
    n_passos = len(dados["passos"])
    largura, altura, margem = 0.78, 1.20, 0.05
    vao_do_aceito = 0.44            # vão maior entre os dois últimos passos, onde fica o rótulo "aceito"
    vao = (largura_figura - 2 * margem - n_passos * largura - vao_do_aceito) / (n_passos - 2)
    y = 1.12
    centros = [margem + largura / 2 + i * (largura + vao) for i in range(n_passos - 1)]
    centros.append(centros[-1] + largura + vao_do_aceito)
    for i, (x, texto) in enumerate(zip(centros, dados["passos"]), start=1):
        _caixa(eixo, f"passo_{i}", (x, y), largura, altura, f"{i}. {texto}", COR_NEUTRA, CINZA, largura_do_texto=14,
               fonte=FONTE_DA_FIGURA_3_1)
    for esquerda, direita in zip(centros[:-1], centros[1:]):
        _seta(eixo, [(esquerda + largura / 2, y), (direita - largura / 2, y)])
    penultimo, ultimo = centros[-2], centros[-1]
    _rotulo(eixo, "aceito", ((penultimo + ultimo) / 2, y + 0.05), dados["rotulo_aceito"], vertical="bottom")
    topo = y + altura / 2
    _seta(eixo, [(penultimo + 0.22, topo), (penultimo + 0.22, topo + 0.20), (penultimo - 0.22, topo + 0.20),
                 (penultimo - 0.22, topo)])
    _rotulo(eixo, "nao_aceito", (penultimo, topo + 0.25), dados["rotulo_nao_aceito"], vertical="bottom")
    _caixa(eixo, "nota", (largura_figura / 2, 0.22), 4.6, 0.26, dados["nota"], "white", CINZA, largura_do_texto=200,
           tracejada=True)
    return figura


def fig_algoritmo(textos):
    """Figura 3.5: algoritmo com restrições verificadas por simulação, para uma duração T (linhas 4656-4694).

    Coluna: Entradas, a), b), c), d), decisão do erro tipo I, decisão do poder, desenho aceito e repetição
    para cada T. "não" do erro tipo I volta a b) ("recalibra"); "não" do poder leva a "Aumenta n", de onde
    "repete a verificação" volta a d) e "se n > n_max ou após oito verificações" leva a "Duração T inviável"
    (etapas descritas em contexto/dissertacao_AnaOvidio.md:4650-4654). Cores: a) e c) em lilás (expressões
    analíticas), b) e d) em laranja (simulação); as demais caixas, neutras.
    """
    dados = textos.figura_3_5
    largura_figura, altura_figura = 6.2, 7.3
    figura, eixo = _eixo_em_polegadas(largura_figura, altura_figura)
    x, largura = 2.55, 3.5
    lilas, laranja = cor_clara(ROXO), cor_clara(LARANJA)
    y = dict(entradas=6.95, a=6.20, b=5.40, c=4.60, d=3.80, erro=2.95, poder=2.05, aceito=1.20, repete=0.45)
    altura = 0.50
    _caixa(eixo, "entradas", (x, y["entradas"]), largura, 0.40, dados["entradas"], COR_NEUTRA, CINZA, 62)
    _caixa(eixo, "etapa_a", (x, y["a"]), largura, altura, dados["etapa_a"], lilas, ROXO, 62)
    _caixa(eixo, "etapa_b", (x, y["b"]), largura, altura, dados["etapa_b"], laranja, LARANJA, 62)
    _caixa(eixo, "etapa_c", (x, y["c"]), largura, altura, dados["etapa_c"], lilas, ROXO, 62)
    _caixa(eixo, "etapa_d", (x, y["d"]), largura, altura, dados["etapa_d"], laranja, LARANJA, 62)
    largura_losango, altura_losango = 1.9, 0.62
    _losango(eixo, "decisao_erro", (x, y["erro"]), largura_losango, altura_losango, dados["decisao_erro"])
    _losango(eixo, "decisao_poder", (x, y["poder"]), largura_losango, altura_losango, dados["decisao_poder"])
    _caixa(eixo, "aceito", (x, y["aceito"]), largura, 0.40, dados["aceito"], COR_NEUTRA, CINZA, 62)
    _caixa(eixo, "repete", (x, y["repete"]), largura, 0.50, dados["repete"], COR_NEUTRA, CINZA, 62)
    x_direita, largura_direita = 5.25, 1.55
    _caixa(eixo, "aumenta", (x_direita, y["poder"]), largura_direita, 0.50, dados["aumenta"], COR_NEUTRA, CINZA, 24)
    _caixa(eixo, "inviavel", (x_direita, y["aceito"]), largura_direita, 0.40, dados["inviavel"], COR_NEUTRA, CINZA, 24)
    # coluna principal
    _seta(eixo, [(x, y["entradas"] - 0.20), (x, y["a"] + altura / 2)])
    _seta(eixo, [(x, y["a"] - altura / 2), (x, y["b"] + altura / 2)])
    _seta(eixo, [(x, y["b"] - altura / 2), (x, y["c"] + altura / 2)])
    _seta(eixo, [(x, y["c"] - altura / 2), (x, y["d"] + altura / 2)])
    _seta(eixo, [(x, y["d"] - altura / 2), (x, y["erro"] + altura_losango / 2)])
    _seta(eixo, [(x, y["erro"] - altura_losango / 2), (x, y["poder"] + altura_losango / 2)])
    _rotulo(eixo, "sim_erro", (x + 0.08, (y["erro"] + y["poder"]) / 2), dados["rotulo_sim_erro"], alinhamento="left")
    _seta(eixo, [(x, y["poder"] - altura_losango / 2), (x, y["aceito"] + 0.20)])
    _rotulo(eixo, "sim_poder", (x + 0.08, (y["poder"] - altura_losango / 2 + y["aceito"] + 0.20) / 2),
            dados["rotulo_sim_poder"], alinhamento="left")
    _seta(eixo, [(x, y["aceito"] - 0.20), (x, y["repete"] + 0.25)])
    # erro tipo I violado: recalibra, volta a b)
    x_esquerda = 0.38
    _seta(eixo, [(x - largura_losango / 2, y["erro"]), (x_esquerda, y["erro"]), (x_esquerda, y["b"]),
                 (x - largura / 2, y["b"])])
    _rotulo(eixo, "nao_erro", (x - largura_losango / 2 - 0.06, y["erro"] + 0.06), dados["rotulo_nao_erro"],
            alinhamento="right", vertical="bottom")
    eixo.text(x_esquerda - 0.07, (y["erro"] + y["b"]) / 2, dados["rotulo_recalibra"], ha="right", va="center",
              rotation=90, fontsize=FONTE_DO_ROTULO, color=CINZA, gid="rotulo_recalibra")
    # poder violado: aumenta n, repete a verificação ou declara a duração inviável
    _seta(eixo, [(x + largura_losango / 2, y["poder"]), (x_direita - largura_direita / 2, y["poder"])])
    _rotulo(eixo, "nao_poder", (x + largura_losango / 2 + 0.06, y["poder"] + 0.06), dados["rotulo_nao_poder"],
            alinhamento="left", vertical="bottom")
    _seta(eixo, [(x_direita, y["poder"] + 0.25), (x_direita, y["d"]), (x + largura / 2, y["d"])])
    _rotulo(eixo, "repete_verificacao", (x_direita + 0.07, (y["poder"] + 0.25 + y["d"]) / 2),
            quebra_linhas(dados["rotulo_repete_verificacao"], 10), alinhamento="left")
    _seta(eixo, [(x_direita, y["poder"] - 0.25), (x_direita, y["aceito"] + 0.20)])
    _rotulo(eixo, "limite", (x_direita + 0.07, (y["poder"] - 0.25 + y["aceito"] + 0.20) / 2),
            quebra_linhas(dados["rotulo_limite"], 12), alinhamento="left")
    return figura


def fluxogramas(textos):
    """As duas figuras, com o nome do arquivo de saída."""
    return {"fig_3_1_procedimento": fig_procedimento(textos), "fig_3_5_algoritmo": fig_algoritmo(textos)}
