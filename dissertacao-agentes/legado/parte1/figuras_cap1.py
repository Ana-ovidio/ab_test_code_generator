"""Figuras da Seção 1.5 a partir de estimativas_diarias_cap1.csv (gerado por sim_cap1.py)."""
import os
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullFormatter
from matplotlib.lines import Line2D
from pathlib import Path
AQUI = Path(__file__).resolve().parent
(AQUI / "figuras").mkdir(exist_ok=True)
d = pd.read_csv(AQUI / "estimativas_diarias_cap1.csv")
plt.rcParams.update({"font.size":9,"axes.titlesize":9,"axes.labelsize":9,"legend.fontsize":8,"xtick.labelsize":7,
 "ytick.labelsize":7,"axes.spines.top":False,"axes.spines.right":False,"axes.titlelocation":"left",
 "axes.linewidth":0.6,"xtick.major.width":0.6,"ytick.major.width":0.6,"legend.frameon":False,"pdf.fonttype":42})
CINZA="#6B6B6B"
ESTILO={"M1":dict(color="#B5832A",marker="o",lw=0.6,ms=2.2,mfc="white",mew=0.55,zorder=2),
 "M2":dict(color="#D9785A",marker="s",lw=0.7,ms=1.9,mew=0,ls=(0,(3,1.3)),zorder=3),
 "M2c":dict(color="#A8452D",marker="^",lw=0.7,ms=2.3,mew=0,zorder=4),
 "M3":dict(color="#2F7F73",lw=1.1,zorder=5)}
NOME={"M1":"M1: efeito por período","M2":"M2: decaimento exponencial","M2c":"M2c: decaimento, $W$ centrado","M3":"M3: espaço de estados"}
CONST={"simples":ESTILO["M1"],"det":dict(ESTILO["M2c"],ls=(0,(3,1.3))),"ee":ESTILO["M3"]}
NOMEC={"simples":"Linear simples","det":"Tendência e sazonalidade determinísticas","ee":"Espaço de estados"}
virg=FuncFormatter(lambda v,p:f"{v:.1f}".replace(".",",").replace("-","−"))
virgv=FuncFormatter(lambda v,p:f"{v:g}".replace(".",","))
MARG=dict(left=0.09,right=0.985,top=0.905,bottom=0.315,wspace=0.07)
LEG=dict(loc="lower center",ncol=3,bbox_to_anchor=(0.5,0.0),columnspacing=1.2,handlelength=2.4)
dias=np.arange(1,31)

def base(cens,titulos):
    fig,axes=plt.subplots(1,len(cens),figsize=(6.3,2.7),sharex=True,sharey=True)
    for ax,c,t in zip(axes,cens,titulos):
        ax.set_title(t,loc="left"); ax.set_xlim(0,31); ax.set_xticks([1,8,15,22,29]); ax.set_xlabel("Dia $t$")
        ax.grid(True,color="#E6E6E6",lw=.4); ax.set_axisbelow(True)
    fig.subplots_adjust(**MARG); return fig,axes

def salva(fig,nome):
    fig.savefig(AQUI/"figuras"/f"{nome}.pdf"); plt.close(fig)

def efeito(cens,titulos,modelos,est,nomes,nome,ylim,real=True):
    fig,axes=base(cens,titulos)
    for ax,c in zip(axes,cens):
        s=d[d.cenario==c].sort_values("dia")
        ax.axhline(.25,color=CINZA,lw=.7,ls=(0,(1,1.8)))
        if real: ax.plot(dias,s.tau_t,color=CINZA,lw=.9,ls=(0,(4,2)),zorder=1)
        for m in modelos: ax.plot(dias,s["tau_"+m],**est[m])
        ax.set_ylim(*ylim); ax.yaxis.set_major_formatter(virg)
    axes[0].set_ylabel(r"Efeito estimado no dia $t$")
    h=[Line2D([],[],**est[m]) for m in modelos]; l=[nomes[m] for m in modelos]
    if real:
        h+=[Line2D([],[],color=CINZA,lw=.9,ls=(0,(4,2))),Line2D([],[],color=CINZA,lw=.7,ls=(0,(1,1.8)))]
        l+=[r"Efeito verdadeiro do dia, $\tau_t$",r"Efeito de longo prazo, $\bar{\tau}$"]
    else:
        h+=[Line2D([],[],color=CINZA,lw=.7,ls=(0,(1,1.8)))]; l+=[r"Efeito verdadeiro, $\tau$"]
    fig.legend(h,l,**LEG); salva(fig,nome)

def variancia(cens,titulos,modelos,est,nomes,nome):
    fig,axes=base(cens,titulos)
    for ax,c in zip(axes,cens):
        s=d[d.cenario==c].sort_values("dia")
        for k in (5,12,19,26): ax.axvspan(k-.5,k+2.5,color="#EBEBEB",lw=0,zorder=0)
        for m in modelos: ax.plot(dias,s["var_"+m],**est[m])
        ax.set_yscale("log"); ax.set_ylim(5e-4,4.5e-2); ax.set_yticks([1e-3,3e-3,1e-2,3e-2])
        ax.yaxis.set_major_formatter(virgv); ax.yaxis.set_minor_formatter(NullFormatter())
    axes[0].set_ylabel(r"Variância estimada no dia $t$")
    h=[Line2D([],[],**est[m]) for m in modelos]+[plt.Rectangle((0,0),1,1,color="#EBEBEB")]
    fig.legend(h,[nomes[m] for m in modelos]+["Sexta-feira a domingo"],**LEG); salva(fig,nome)

M=["M1","M2","M2c","M3"]; C=["simples","det","ee"]
T=lambda p:[f"{p}C: efeito constante",f"{p}N: novidade",f"{p}Q: queda linear"]
efeito(["DC","DN","DQ"],T("D"),M,ESTILO,NOME,"sim_det_efeito",(-0.15,0.92))
efeito(["EC","EN","EQ"],T("E"),M,ESTILO,NOME,"sim_est_efeito",(-0.15,0.92))
variancia(["DC","DN","DQ"],T("D"),M,ESTILO,NOME,"sim_det_variancia")
variancia(["EC","EN","EQ"],T("E"),M,ESTILO,NOME,"sim_est_variancia")
B=["DC: base determinística","EC: base estocástica"]
efeito(["DC","EC"],B,C,CONST,NOMEC,"sim_constantes_efeito",(0.0,0.62),real=False)
variancia(["DC","EC"],B,C,CONST,NOMEC,"sim_constantes_variancia")
