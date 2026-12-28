"""Resultado parcial de etapas longas: gravação, leitura conferida pela configuração e tempo acumulado.

Mesma lógica das etapas retomáveis da Parte 3 (src/abssm/parte3/etapas.py:56-97), em funções públicas para as
demais partes. O arquivo parcial guarda a assinatura (perfil e configuração inteira), os resultados já
calculados e o tempo gasto; só é reaproveitado se a assinatura for a mesma.
"""
import json
import logging

from abssm.infra.es import grava_json, le_json

_registro = logging.getLogger(__name__)


def _normaliza(dados):
    """Mesma estrutura depois de passar por JSON (listas no lugar de tuplas), para comparar com o arquivo."""
    return json.loads(json.dumps(dados))


def assinatura(perfil, configuracao):
    """O que precisa ser igual para reaproveitar um resultado parcial: perfil e configuração inteira."""
    return dict(perfil=perfil, configuracao=configuracao)


def le_parcial(caminho, assinatura_atual, do_zero):
    """Resultado parcial de uma execução interrompida, se foi feito com a mesma configuração; senão None."""
    if do_zero or not caminho.exists():
        return None
    parcial = le_json(caminho)
    if parcial.get("assinatura") != _normaliza(assinatura_atual):
        _registro.warning("resultado parcial em %s foi feito com outra configuração e será ignorado", caminho)
        return None
    return parcial


def grava_parcial(caminho, assinatura_atual, resultados, execucao):
    """Grava os resultados já calculados, com a assinatura e o tempo acumulado da etapa."""
    grava_json(caminho, dict(assinatura=assinatura_atual, resultados=resultados, tempo=execucao.tempo_acumulado()))


def retoma(execucao, parcial):
    """Passa ao registro da etapa o tempo já gasto, guardado no bloco "tempo" do arquivo parcial."""
    tempo = parcial.get("tempo", {})
    execucao.registra_retomada(tempo.get("inicio_da_primeira_execucao"), tempo.get("segundos_acumulados", 0.0),
                               tempo.get("retomadas", 0))


def atualiza_tempo_do_parcial(caminho, execucao):
    """Ao sair de uma etapa interrompida, grava no arquivo parcial o tempo gasto até a interrupção."""
    if caminho.exists():
        parcial = le_json(caminho)
        parcial["tempo"] = execucao.tempo_acumulado()
        grava_json(caminho, parcial)
