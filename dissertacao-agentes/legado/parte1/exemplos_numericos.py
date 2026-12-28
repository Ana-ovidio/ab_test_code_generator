"""Exemplo motivador e tabelas de dados dos exemplos das Seções 1.1 e 1.2.

Uso: python3 exemplos_numericos.py
"""
import numpy as np

EPS = np.array([-0.80, 0.30, -0.20, 0.70, 0.10, -0.50, 0.60, -0.20])   # erros usados nos dois exemplos
TAU = 0.25


def motivador():
    print("== Exemplo motivador ==")
    print(f"desvio-padrão da diferença diária: {1.5 * np.sqrt(1/200 + 1/200):.2f}")
    semana = np.array([-1.0, -1.2, -0.9, -0.4, 0.7, 1.7, 1.1])          # segunda a domingo
    print(f"sábado menos terça-feira: {semana[5] - semana[1]:.1f};  tendência em 30 dias: {0.03 * 29:.2f}")
    efeito = 0.25 + 0.30 * 0.8 ** np.arange(30)
    print(f"efeito médio: {efeito[:7].mean():.2f} na primeira semana, {efeito.mean():.2f} em 30 dias")


def exemplo_1_1():
    print("\n== Seção 1.1: modelo linear simples ==")
    W = np.repeat([0, 1], 4)
    y = 2 + TAU * W + EPS
    print("unidade  W   erro     y")
    for i in range(8):
        print(f"{i+1:7d}  {W[i]}  {EPS[i]:+.2f}  {y[i]:.2f}")
    y0, y1 = y[W == 0], y[W == 1]
    sqr = ((y0 - y0.mean()) ** 2).sum() + ((y1 - y1.mean()) ** 2).sum()
    s2 = sqr / 6
    print(f"médias {y0.mean():.2f} e {y1.mean():.2f};  efeito estimado {y1.mean() - y0.mean():.2f}")
    print(f"variância teórica {1/4 + 1/4:.2f};  SQR {sqr:.2f};  s2 {s2:.2f};  "
          f"variância estimada {s2 / 2:.2f};  erro-padrão {np.sqrt(s2 / 2):.2f}")


def exemplo_1_2():
    print("\n== Seção 1.2: tendência e sazonalidade determinísticas ==")
    W = np.array([0, 1, 1, 0, 0, 1, 1, 0.0])
    t = np.arange(1, 9.0)
    sen, cos = np.sin(2 * np.pi * t / 12), np.cos(2 * np.pi * t / 12)
    y = np.round(2 + TAU * W + 0.8 * t + 0.9 * sen + 0.4 * cos + EPS, 2)
    print("i  W  t  S   erro     y")
    for i in range(8):
        print(f"{i+1}  {W[i]:.0f}  {t[i]:.0f}  {t[i]:.0f}  {EPS[i]:+.2f}  {y[i]:.2f}")
    Z = np.column_stack([np.ones(8), t, sen, cos])
    M = np.eye(8) - Z @ np.linalg.solve(Z.T @ Z, Z.T)                   # matriz residual M_Z
    Wt, Yt = M @ W, M @ y
    tau = Wt @ Yt / (Wt @ Wt)
    s2 = ((Yt - tau * Wt) ** 2).sum() / 3
    print("W residual:", np.round(Wt, 3))
    print("Y residual:", np.round(Yt, 3))
    print(f"efeito = {Wt @ Yt:.4f} / {Wt @ Wt:.4f} = {tau:.3f};  R2 de W: {1 - Wt @ Wt / 2:.4f}")
    print(f"variância teórica {1 / (Wt @ Wt):.3f};  erro-padrão {np.sqrt(1 / (Wt @ Wt)):.3f};  "
          f"s2 {s2:.2f};  variância estimada {s2 / (Wt @ Wt):.2f}")


if __name__ == "__main__":
    motivador()
    exemplo_1_1()
    exemplo_1_2()
