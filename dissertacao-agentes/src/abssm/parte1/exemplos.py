"""PRG1-01: exemplo motivador e exemplos numéricos das Seções 2.1.5 e 2.2.3.

Migrado de legado/parte1/exemplos_numericos.py (motivador, exemplo_1_1, exemplo_1_2). O programa antigo só
imprime; aqui cada função devolve os valores (sem arredondar) e texto_dos_exemplos monta as mesmas linhas
impressas. `ctx:N` é contexto/dissertacao_AnaOvidio.txt:N.
"""
import numpy as np

# Posições no perfil semanal (segunda a domingo) usadas na frase "2,9 unidades maior aos sábados do que às
# terças-feiras" (ctx:1130; legado/parte1/exemplos_numericos.py:15).
INDICE_DA_TERCA, INDICE_DO_SABADO = 1, 5


def exemplo_motivador(cfg):
    """Números do exemplo motivador (ctx:1124-1137).

    Desvio-padrão da diferença de médias de um dia, equação (2.10) com n0 = n1; diferença entre sábado e
    terça-feira; tendência acumulada entre o primeiro e o último dia; e média de E[tau_t] da equação (2.39)
    na primeira semana e em todo o teste. Migrada de motivador (legado/parte1/exemplos_numericos.py:11-17).
    cfg: abssm.parte1.parametros.ExemploMotivador.
    """
    semana = np.array(cfg.perfil_semanal)
    efeito = cfg.efeito_longo_prazo + cfg.excedente_inicial * cfg.persistencia ** np.arange(cfg.n_dias)
    return dict(
        desvio_da_diferenca_diaria=cfg.desvio_erro * np.sqrt(1 / cfg.unidades_por_grupo + 1 / cfg.unidades_por_grupo),
        sabado_menos_terca=semana[INDICE_DO_SABADO] - semana[INDICE_DA_TERCA],
        tendencia_acumulada=cfg.inclinacao_diaria * (cfg.n_dias - 1),
        efeito_medio_primeira_semana=efeito[:cfg.dias_da_primeira_semana].mean(),
        efeito_medio_total=efeito.mean())


def exemplo_diferenca_de_medias(cfg):
    """Exemplo da Seção 2.1.5 (ctx:1330-1391): oito unidades, diferença de médias e sua variância.

    Efeito pela equação (2.5); variância teórica pela equação (2.10) com sigma^2 do mecanismo gerador;
    sigma^2 estimada por SQR/(n - 2) (ctx:1369-1373) e variância estimada pela mesma equação (2.10).
    Migrada de exemplo_1_1 (legado/parte1/exemplos_numericos.py:20-32).
    cfg: abssm.parte1.parametros.ExemplosLineares.
    """
    erros = np.array(cfg.erros)
    atribuicao = np.array(cfg.atribuicao_2_1_5)
    y = cfg.intercepto + cfg.efeito * atribuicao + erros
    y_controle, y_tratamento = y[atribuicao == 0], y[atribuicao == 1]
    n_controle, n_tratamento = len(y_controle), len(y_tratamento)
    soma_quadrados_residuos = (((y_controle - y_controle.mean()) ** 2).sum()
                               + ((y_tratamento - y_tratamento.mean()) ** 2).sum())
    variancia_residual = soma_quadrados_residuos / (len(y) - 2)
    soma_dos_inversos = 1 / n_controle + 1 / n_tratamento
    variancia_estimada = variancia_residual * soma_dos_inversos
    return dict(
        atribuicao=atribuicao, erros=erros, y=y, media_controle=y_controle.mean(),
        media_tratamento=y_tratamento.mean(), efeito=y_tratamento.mean() - y_controle.mean(),
        variancia_teorica=cfg.variancia_do_erro * soma_dos_inversos,
        erro_padrao_teorico=np.sqrt(cfg.variancia_do_erro * soma_dos_inversos),
        soma_quadrados_residuos=soma_quadrados_residuos, variancia_residual=variancia_residual,
        variancia_estimada=variancia_estimada, erro_padrao_estimado=np.sqrt(variancia_estimada))


def exemplo_frisch_waugh_lovell(cfg):
    """Exemplo da Seção 2.2.3 (ctx:1486-1522): tendência e par seno-cosseno, por Frisch-Waugh-Lovell.

    Z = [1, t, sen, cos] (equação (2.12)); M_Z = I - Z(Z'Z)^{-1}Z' (equação (2.13)); efeito pela equação
    (2.14); R^2 de W sobre Z pela equação (2.16), 1 - W'M_Z W / (n1 n0 / n); variância teórica pela equação
    (2.15); sigma^2 estimada com n - 5 graus de liberdade (ctx:1521). O vetor y é arredondado antes da
    projeção, como na tabela de ctx:1494-1501. Migrada de exemplo_1_2
    (legado/parte1/exemplos_numericos.py:35-53).
    cfg: abssm.parte1.parametros.ExemplosLineares.
    """
    erros = np.array(cfg.erros)
    atribuicao = np.array(cfg.atribuicao_2_2_3, dtype=float)
    n_unidades = len(erros)
    tempo = np.arange(1, n_unidades + 1.0)
    seno = np.sin(2 * np.pi * tempo / cfg.periodo_do_ciclo)
    cosseno = np.cos(2 * np.pi * tempo / cfg.periodo_do_ciclo)
    y = np.round(cfg.intercepto + cfg.efeito * atribuicao + cfg.coeficiente_tendencia * tempo
                 + cfg.coeficiente_seno * seno + cfg.coeficiente_cosseno * cosseno + erros,
                 cfg.casas_do_arredondamento)
    calendario = np.column_stack([np.ones(n_unidades), tempo, seno, cosseno])
    residual = np.eye(n_unidades) - calendario @ np.linalg.solve(calendario.T @ calendario, calendario.T)
    atribuicao_residual, y_residual = residual @ atribuicao, residual @ y
    numerador, denominador = atribuicao_residual @ y_residual, atribuicao_residual @ atribuicao_residual
    efeito = numerador / denominador
    graus_de_liberdade = n_unidades - (calendario.shape[1] + 1)
    variancia_residual = ((y_residual - efeito * atribuicao_residual) ** 2).sum() / graus_de_liberdade
    n_tratamento = atribuicao.sum()
    n_controle = n_unidades - n_tratamento
    return dict(
        atribuicao=atribuicao, tempo=tempo, erros=erros, y=y, atribuicao_residual=atribuicao_residual,
        y_residual=y_residual, numerador=numerador, denominador=denominador, efeito=efeito,
        r2_da_atribuicao=1 - denominador / (n_tratamento * n_controle / n_unidades),
        variancia_teorica=cfg.variancia_do_erro / denominador,
        erro_padrao_teorico=np.sqrt(cfg.variancia_do_erro / denominador),
        graus_de_liberdade=graus_de_liberdade, variancia_residual=variancia_residual,
        variancia_estimada=variancia_residual / denominador)


def texto_dos_exemplos(motivador, medias, fwl):
    """Linhas impressas pelo programa antigo, com a numeração atual das seções nos títulos.

    Mesmos formatos de legado/parte1/exemplos_numericos.py:12-17, 24-32 e 41-53 (os títulos antigos citam as
    Seções 1.1 e 1.2; no texto atual são 2.1.5 e 2.2.3).
    """
    linhas = ["== Exemplo motivador ==",
              f"desvio-padrão da diferença diária: {motivador['desvio_da_diferenca_diaria']:.2f}",
              f"sábado menos terça-feira: {motivador['sabado_menos_terca']:.1f};  "
              f"tendência em 30 dias: {motivador['tendencia_acumulada']:.2f}",
              f"efeito médio: {motivador['efeito_medio_primeira_semana']:.2f} na primeira semana, "
              f"{motivador['efeito_medio_total']:.2f} em 30 dias",
              "", "== Seção 2.1.5: modelo linear simples ==", "unidade  W   erro     y"]
    for i in range(len(medias["y"])):
        linhas.append(f"{i+1:7d}  {medias['atribuicao'][i]}  {medias['erros'][i]:+.2f}  {medias['y'][i]:.2f}")
    linhas += [f"médias {medias['media_controle']:.2f} e {medias['media_tratamento']:.2f};  "
               f"efeito estimado {medias['efeito']:.2f}",
               f"variância teórica {medias['variancia_teorica']:.2f};  SQR {medias['soma_quadrados_residuos']:.2f};  "
               f"s2 {medias['variancia_residual']:.2f};  variância estimada {medias['variancia_estimada']:.2f};  "
               f"erro-padrão {medias['erro_padrao_estimado']:.2f}",
               "", "== Seção 2.2.3: tendência e sazonalidade determinísticas ==", "i  W  t  S   erro     y"]
    for i in range(len(fwl["y"])):
        linhas.append(f"{i+1}  {fwl['atribuicao'][i]:.0f}  {fwl['tempo'][i]:.0f}  {fwl['tempo'][i]:.0f}  "
                      f"{fwl['erros'][i]:+.2f}  {fwl['y'][i]:.2f}")
    linhas += [f"W residual: {np.round(fwl['atribuicao_residual'], 3)}",
               f"Y residual: {np.round(fwl['y_residual'], 3)}",
               f"efeito = {fwl['numerador']:.4f} / {fwl['denominador']:.4f} = {fwl['efeito']:.3f};  "
               f"R2 de W: {fwl['r2_da_atribuicao']:.4f}",
               f"variância teórica {fwl['variancia_teorica']:.3f};  erro-padrão {fwl['erro_padrao_teorico']:.3f};  "
               f"s2 {fwl['variancia_residual']:.2f};  variância estimada {fwl['variancia_estimada']:.2f}"]
    return "\n".join(linhas) + "\n"


def para_json(valores):
    """Converte os vetores do NumPy em listas, para gravar em JSON."""
    return {chave: valor.tolist() if isinstance(valor, np.ndarray) else float(valor) if isinstance(valor, np.floating)
            else valor for chave, valor in valores.items()}
