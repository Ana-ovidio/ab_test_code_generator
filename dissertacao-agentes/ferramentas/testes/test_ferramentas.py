# -*- coding: utf-8 -*-
"""Testes das ferramentas do fluxo. Uso: python -m unittest discover -s ferramentas/testes -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import _comum
import compativel_mc
import confere_inventario
import consenso
import inventario_contexto
import inventario_md
import inventario_tex
import kb_buscar
import kb_indexar

AMOSTRA = AQUI / "amostra_tese"
AMOSTRA_MD = AQUI / "amostra_contexto" / "dissertacao_amostra.md"


class TestTermos(unittest.TestCase):
    def test_acentos_latex_e_decimais(self):
        t = _comum.termos(r"Variância de $\hat\tau$ com $\sigma_\xi = 0{,}04$ e 0.04")
        self.assertIn("variancia", t)
        self.assertEqual(_comum.termos("variâncias dos choques nas regiões"), ["variancia", "choque", "regiao"])
        self.assertIn("tau", t)
        self.assertIn("xi", t)
        self.assertEqual(t.count("0.04"), 2)          # 0{,}04 e 0.04 viram o mesmo termo
        self.assertNotIn("de", t)


class TestInventario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = inventario_tex.inventaria(AMOSTRA)

    def test_figuras_com_rotulo_e_situacao_em_disco(self):
        figs = {f["rotulo"]: f for f in self.inv["figuras"]}
        self.assertEqual(set(figs), {"fig:dim_fluxo", "fig:dim_grafo"})
        self.assertIsNone(figs["fig:dim_fluxo"]["em_disco"])             # citada, mas sem arquivo
        self.assertTrue(figs["fig:dim_grafo"]["em_disco"].endswith("fig_3_grafo_conhecido.pdf"))
        self.assertEqual(self.inv["resumo"]["figuras_sem_arquivo"], 1)
        self.assertTrue(figs["fig:dim_grafo"]["legenda"].startswith("Poder planejado"))

    def test_tabelas_gerada_e_digitada(self):
        tabs = {t["rotulo"]: t for t in self.inv["tabelas"]}
        self.assertEqual(tabs["tab:dim_fronteira"]["entradas"], ["tabelas/tab_3_fronteira"])
        self.assertEqual(tabs["tab:dim_entradas"]["entradas"], [])
        self.assertEqual(tabs["tab:dim_entradas"]["celulas_numericas"], 2)

    def test_rotulos_numeros_e_arquivos_citados(self):
        rot = {r["rotulo"]: r["ambiente"] for r in self.inv["rotulos"]}
        self.assertEqual(rot["eq:dim_mde"], "equation")
        numeros = [n["numero"] for n in self.inv["numeros"]]
        for esperado in ("0,86", "1.766", "5\\%", "80\\%", "0{,}20"):
            self.assertIn(esperado, numeros)
        self.assertNotIn("99,9", numeros)                                # estava em comentário
        self.assertIn("parte3_dimensiona.py", [c["nome"] for c in self.inv["citados"]])


class TestIndiceEBusca(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        trechos = list(kb_indexar.trechos_tex(AMOSTRA / "capitulos" / "cap03_amostra.tex"))
        cls.trechos = trechos
        from collections import Counter
        import math
        df = Counter()
        for i, t in enumerate(trechos):
            t["id"] = f"T{i:04d}"
            c = Counter(_comum.termos(t["titulo"] + " " + t["texto"]))
            t["tf"], t["tam"] = dict(c), sum(c.values())
            df.update(c.keys())
        n = len(trechos)
        cls.indice = dict(n=n, tam_medio=sum(t["tam"] for t in trechos) / n, trechos=trechos,
                          idf={k: math.log(1 + (n - v + 0.5) / (v + 0.5)) for k, v in df.items()})

    def test_um_trecho_por_secao_com_linhas(self):
        titulos = [t["titulo"] for t in self.trechos]
        self.assertIn("section: Poder e efeito mínimo detectável", titulos)
        linhas = AMOSTRA.joinpath("capitulos", "cap03_amostra.tex").read_text(encoding="utf-8").split("\n")
        for t in self.trechos:                       # as linhas guardadas contêm o texto guardado
            self.assertIn(t["texto"].split("\n")[0], "\n".join(linhas[t["linha_ini"] - 1:t["linha_fim"]]))

    def test_busca_por_rotulo_e_por_termos(self):
        def_ = kb_buscar.por_rotulo(self.indice, "eq:dim_mde")
        self.assertEqual(len(def_), 1)
        self.assertIn("q_{\\alpha\\beta}", def_[0][1]["texto"])
        cit = kb_buscar.por_rotulo(self.indice, "eq:dim_T_grafo", citado=True)
        self.assertEqual(cit[0][1]["titulo"], "section: Dimensionamento com grafo conhecido")
        melhor = kb_buscar.pontua(self.indice, "regiões por período poder planejado")[0][1]
        self.assertEqual(melhor["titulo"], "section: Dimensionamento com grafo conhecido")
        self.assertEqual(kb_buscar.pontua(self.indice, "blockchain quântico"), [])
        # uma palavra solta em comum ("poder") não basta para devolver um trecho
        self.assertEqual(kb_buscar.pontua(self.indice, "poder computacional de transformers multimodais"), [])


class TestConsenso(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self.raiz_original = consenso.RAIZ
        consenso.RAIZ = self.raiz
        (self.raiz / "src").mkdir()
        (self.raiz / "src" / "poder.py").write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")

    def tearDown(self):
        consenso.RAIZ = self.raiz_original
        self.tmp.cleanup()

    def grava(self, rodada, **pareceres):
        pasta = consenso.pasta_rodada("parte3", rodada)
        pasta.mkdir(parents=True, exist_ok=True)
        base = dict(parte="parte3", rodada=rodada, veredito="aprovado", resumo="ok")
        padrao = dict(
            construtor=dict(base, agente="construtor", alteracoes=[dict(arquivo="src/poder.py", tipo="criado")], respostas=[]),
            validador=dict(base, agente="validador", pendencias=[],
                           verificacoes=[dict(descricao="testes", comando="python -m pytest", resultado="ok")]),
            matematico=dict(base, agente="matematico", pendencias=[]),
            revisor=dict(base, agente="revisor", pendencias=[]))
        for agente, d in padrao.items():
            d.update(pareceres.get(agente, {}))
            (pasta / f"{agente}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def pend(self, pid, estado="aberta", severidade="bloqueante", linha=2):
        return dict(id=pid, severidade=severidade, estado=estado, descricao="variância não confere com a equação",
                    evidencias=[dict(arquivo="src/poder.py", linha=linha)])

    def test_consenso_quando_todos_aprovam(self):
        self.grava(1)
        r = consenso.avalia("parte3", 1)
        self.assertTrue(r["consenso"], r)

    def test_pendencia_aberta_impede(self):
        self.grava(1, matematico=dict(veredito="mudancas_necessarias", pendencias=[self.pend("P3-MAT-001")]))
        r = consenso.avalia("parte3", 1)
        self.assertFalse(r["consenso"])
        self.assertEqual([p["id"] for p in r["abertas"]], ["P3-MAT-001"])

    def test_evidencia_inexistente_invalida_o_parecer(self):
        self.grava(1, revisor=dict(veredito="mudancas_necessarias", pendencias=[self.pend("P3-REV-001", linha=99)]))
        r = consenso.avalia("parte3", 1)
        self.assertIn("revisor", r["invalidos"])
        self.assertIn("linha 99", r["invalidos"]["revisor"][0])

    def test_bloqueante_sem_evidencia_e_id_de_outro_agente(self):
        p = self.pend("P3-VAL-001")
        p["evidencias"] = []
        self.grava(1, revisor=dict(veredito="mudancas_necessarias", pendencias=[p]))
        erros = " ".join(consenso.avalia("parte3", 1)["invalidos"]["revisor"])
        self.assertIn("exige ao menos uma evidência", erros)
        self.assertIn("P<1|2|3|R>-REV-", erros)

    def test_validador_sem_execucao_nao_aprova(self):
        self.grava(1, validador=dict(verificacoes=[dict(descricao="simulação completa", resultado="nao_executado",
                                                        motivo="leva horas")]))
        r = consenso.avalia("parte3", 1)
        self.assertFalse(r["consenso"])
        self.assertEqual(len(r["nao_verificados"]), 1)

    def test_contestacao_sem_treplica_e_estagnacao(self):
        aberto = dict(veredito="mudancas_necessarias", pendencias=[self.pend("P3-REV-002", severidade="melhoria")])
        self.grava(1, revisor=aberto)
        (consenso.pasta_rodada("parte3", 1) / "consenso.json").write_text(
            json.dumps(consenso.avalia("parte3", 1)), encoding="utf-8")
        self.grava(2, revisor=aberto, construtor=dict(respostas=[dict(
            id_pendencia="P3-REV-002", resposta="contestada", justificativa="altera resultado numérico")]))
        r = consenso.avalia("parte3", 2)
        self.assertTrue(r["estagnado"])
        self.assertTrue(any("sem tréplica" in m for m in r["motivos"]))

    def test_pendencia_nao_pode_sumir_entre_rodadas(self):
        self.grava(1, matematico=dict(veredito="mudancas_necessarias", pendencias=[self.pend("P3-MAT-001")]))
        (consenso.pasta_rodada("parte3", 1) / "consenso.json").write_text(
            json.dumps(consenso.avalia("parte3", 1)), encoding="utf-8")
        self.grava(2)                                     # o matemático "esqueceu" a pendência e aprovou
        r = consenso.avalia("parte3", 2)
        self.assertFalse(r["consenso"])
        self.assertIn("P3-MAT-001", r["invalidos"]["matematico"][0])
        self.grava(2, matematico=dict(pendencias=[self.pend("P3-MAT-001", estado="resolvida")]))
        self.assertTrue(consenso.avalia("parte3", 2)["consenso"])


class TestInventarioMd(unittest.TestCase):
    """Texto exportado como Markdown: figuras e tabelas pela legenda, equações pelo número."""

    @classmethod
    def setUpClass(cls):
        cls.inv = inventario_md.inventaria_md(AMOSTRA_MD)

    def test_secoes_com_intervalo_e_titulo_partido(self):
        sec = {s["numero"]: s for s in self.inv["secoes"] if s["numero"]}
        self.assertEqual(sec["3"]["titulo"], "Capítulo 3 Dimensionamento do experimento")
        self.assertEqual(sec["3.2"]["titulo"], "Problema de otimização e método de solução")
        self.assertEqual((sec["3.1"]["linha"], sec["3.1"]["linha_fim"]), (15, 22))
        self.assertEqual(sec["B.1"]["prefixo"], "B")

    def test_figuras_tabelas_e_legenda_partida(self):
        self.assertEqual([f["numero"] for f in self.inv["figuras"]], ["3.1", "3.2", "3.3"])
        self.assertEqual([t["numero"] for t in self.inv["tabelas"]], ["3.1", "3.2"])
        self.assertIn("min que multiplica a amostra", self.inv["figuras"][1]["legenda"])
        self.assertEqual(self.inv["tabelas"][0]["legenda"], "Entradas do dimensionamento")

    def test_equacoes_so_do_corpo_e_enunciados(self):
        # o "(3.1)" do sumário e o "(9.9)" das referências não são equações
        self.assertEqual([e["numero"] for e in self.inv["equacoes"]], ["3.1", "3.2", "B.1"])
        self.assertEqual(self.inv["enunciados"][0]["nome"], "Variância do efeito constante")

    def test_pistas_de_implementacao_e_programas_citados(self):
        pista = self.inv["pistas"][0]
        self.assertTrue({"semente", "replica", "python", ".py"} <= set(pista["termos"]))
        self.assertEqual([c["nome"] for c in self.inv["citados"]], ["parte3_dimensiona.py", "parte3_figuras.py"])


class TestConfereInventario(unittest.TestCase):
    """O inventário do agente matemático só passa se bater com o texto e com o código."""
    MD = "ferramentas/testes/amostra_contexto/dissertacao_amostra.md"
    FIG = "legado/parte3/parte3_figuras.py"

    @classmethod
    def setUpClass(cls):
        cls.ctx = inventario_contexto.inventaria(AMOSTRA_MD.parent)
        cls.linha = {("figura", f["numero"]): f["linha"] for f in cls.ctx["figuras"]}
        cls.linha.update({("tabela", t["numero"]): t["linha"] for t in cls.ctx["tabelas"]})

    def test_itens_recebem_a_parte_pelo_prefixo(self):
        self.assertTrue(all(f["parte"] == "parte3" for f in self.ctx["figuras"]))
        self.assertEqual(self.ctx["resumo"]["por_parte"]["parte3"]["tabelas"], 2)
        self.assertEqual([e["parte"] for e in self.ctx["equacoes"]], ["parte3", "parte3", "parte3"])   # B -> parte3

    def artefato(self, i, tipo, numero, situacao, **extra):
        return dict(id=f"A3-{i:03d}", tipo=tipo, situacao=situacao,
                    no_texto=dict(arquivo=self.MD, linha=self.linha[(tipo, numero)], numero=numero), **extra)

    def inventario(self):
        return dict(
            parte="parte3", fontes_lidas=[self.MD, self.FIG],
            programas=[
                dict(id="PRG3-01", nome="figuras", finalidade="figuras e tabelas do capítulo", origem="codigo_disponivel",
                     codigo=dict(arquivo=self.FIG), evidencias=[f"{self.MD}:37"]),
                dict(id="PRG3-02", nome="simulacao", finalidade="taxas de rejeição por Monte Carlo",
                     origem="inferido_do_texto", codigo=None, evidencias=[f"{self.MD}:37"],
                     nao_determinado_pelo_texto=[dict(item="sementes", escolha="SeedSequence(1)",
                                                      justificativa="o texto não informa as sementes")])],
            artefatos=[
                self.artefato(1, "figura", "3.1", "sem_calculo", justificativa="fluxograma do procedimento"),
                self.artefato(2, "figura", "3.2", "codigo_disponivel",
                              gerador=dict(arquivo=self.FIG, funcao="fig_grafo_candidato")),
                self.artefato(3, "figura", "3.3", "inferido_do_texto", programa="PRG3-02", evidencias=[f"{self.MD}:39"]),
                self.artefato(4, "tabela", "3.1", "sem_calculo", justificativa="lista de entradas, só texto"),
                self.artefato(5, "tabela", "3.2", "codigo_disponivel", gerador=dict(arquivo=self.FIG, funcao="tabelas"))],
            equacoes=[dict(numero="3.1", origem=f"{self.MD}:19", implementada_em="legado/parte3/parte3_dimensiona.py:147",
                           programa="PRG3-01")],
            parametros=[dict(nome="R", valor=10000, origem_texto=f"{self.MD}:37")])

    def test_inventario_fiel_passa(self):
        inv = self.inventario()
        self.assertEqual(confere_inventario.confere("parte3", inv, self.ctx), [])
        self.assertIn("1 inferidos do texto, com 1 escolhas", confere_inventario.resumo(inv))

    def test_invencao_omissao_e_inferencia_sem_base(self):
        inv = self.inventario()
        inv["artefatos"][1]["gerador"]["funcao"] = "fig_fator"                    # função que não existe
        inv["artefatos"][2]["evidencias"] = ["legado/parte3/parte3_figuras.py:1"]  # inferência sem linha do texto
        inv["artefatos"][3]["no_texto"]["numero"] = "3.9"                          # número que o texto não traz
        del inv["artefatos"][4]                                                    # tabela 3.2 sem destino
        del inv["programas"][1]["nao_determinado_pelo_texto"]
        inv["programas"][1]["evidencias"] = []
        inv["equacoes"].append(dict(numero="3.77", origem=f"{self.MD}:9999"))
        erros = " | ".join(confere_inventario.confere("parte3", inv, self.ctx))
        for esperado in ("função 'fig_fator' não existe", "artefato inferido exige ao menos uma evidência no texto",
                         "o texto traz o número 3.1, não '3.9'", "tabela do texto sem destino no inventário: Tabela 3.2",
                         "programa inferido exige ao menos uma evidência no texto",
                         "exige a lista 'nao_determinado_pelo_texto'", "não há equação com esse número",
                         "linha 9999 não existe"):
            self.assertIn(esperado, erros)


class TestCompativelMC(unittest.TestCase):
    def test_taxa_dentro_e_fora_do_erro_de_monte_carlo(self):
        # 0,055 com 10.000 réplicas em cada execução: erro-padrão conjunto de cerca de 0,0032
        self.assertTrue(compativel_mc.avalia("taxa", "0,055", 0.049, reps=10000)["compativel"])
        self.assertFalse(compativel_mc.avalia("taxa", "0,055", 0.070, reps=10000)["compativel"])

    def test_porcentagem_e_arredondamento(self):
        r = compativel_mc.avalia("taxa", "97,0%", 0.955, reps=200)
        self.assertAlmostEqual(r["texto"], 0.97)
        self.assertTrue(r["compativel"])
        self.assertEqual(compativel_mc.le_numero("0{,}026"), (0.026, 0.0005))

    def test_media_com_erro_padrao(self):
        self.assertTrue(compativel_mc.avalia("media", "0,026", 0.0274, ep=0.0011)["compativel"])
        self.assertFalse(compativel_mc.avalia("media", "0,026", 0.0400, ep=0.0011)["compativel"])

if __name__ == "__main__":
    unittest.main()
