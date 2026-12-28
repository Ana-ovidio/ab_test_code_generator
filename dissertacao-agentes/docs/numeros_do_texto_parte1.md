# Números do texto corrido da Parte 1 (PRG1-08)

Gerado por `python -m abssm parte1 numeros`. Origem dos resultados: `guardados`, perfil `completo`.
`ctx:N` é `contexto/dissertacao_AnaOvidio.txt:N`. Regras: `igual`, o valor arredondado meio para cima às casas impressas é o impresso; `no_maximo`, o texto diz "no máximo"; `faixa_contem`, o texto diz "cerca de" e o impresso fica entre o menor e o maior valor calculados.

| Id | Linha | O que é | Impresso | Calculado | Regra | Confere |
|---|---|---|---|---|---|---|
| N1-01 | ctx:1893 | limite da variância filtrada do nível, P_mumu, em experimentos mais longos | 0,021 | 0,0207108 | igual | sim |
| N1-02 | ctx:1895 | limite da soma das entradas da linha do nível no ganho | 0,83 | 0,828427 | igual | sim |
| N1-03 | ctx:2005 | meia-vida com phi = 0,8, em períodos | 3,1 | 3,10628 | igual | sim |
| N1-04 | ctx:2329 | meia-vida da trajetória de novidade, em dias (cerca de 3) | 3 | 3,10628 | igual | sim |
| N1-05 | ctx:2371 | maior aumento da log-verossimilhança com 48 pontos sorteados em vez de 16 | 0,07 | 0,0664528 | igual | sim |
| N1-06 | ctx:2372 | ajustes em que tau_30 mudou mais de 0.005 | 4 | 4 | igual | sim |
| N1-07 | ctx:2373 | proporção de ajustes (%) com log-verossimilhança mais de 0.1 abaixo na busca em log sigma^2 | 22 | 21,6667 | igual | sim |
| N1-08 | ctx:2402 | menor erro-padrão de Monte Carlo (pontos percentuais) entre as coberturas das Tabelas 2.7 e 2.8 | 1,1 | 1,10397 | igual | sim |
| N1-09 | ctx:2402 | maior erro-padrão de Monte Carlo (pontos percentuais) entre as coberturas das Tabelas 2.7 e 2.8 | 3,2 | 3,20858 | igual | sim |
| N1-10 | ctx:2403 | erro-padrão de Monte Carlo (pontos percentuais) de uma cobertura de 95% com as repetições dos modelos com tau constante | 0,5 | 0,48734 | igual | sim |
| N1-11 | ctx:2404 | erro-padrão da razão entre variâncias, raiz(2/(R - 1)) | 0,03 | 0,0316307 | igual | sim |
| N1-12 | ctx:2406 | maior mudança da REQM de M3 com a exclusão de oito períodos | 0,003 | 0,00270939 | no_maximo | sim |
| N1-13 | ctx:2406 | maior mudança (pontos percentuais) das coberturas de M3 (tau_30 e tau_bar) com a exclusão de oito períodos | 3 | 3 | no_maximo | sim |
| N1-14 | ctx:2413 | razão entre a variância da diferença de médias e a do modelo determinístico a partir do oitavo dia, em DC e EC (cerca de 1,5): menor e maior valor | 1,5 | 1,3453 a 1,59526 | faixa_contem | sim |
| N1-15 | ctx:2414 | maior redução (%) da variância do espaço de estados em relação ao modelo determinístico no cenário EC | 18 | 18,4099 | igual | sim |
| N1-16 | ctx:2479 | phi estimado por M3 no dia 10 do cenário EN, na primeira repetição | 0,02 | 0,0198433 | igual | sim |
| N1-17 | ctx:2479 | phi estimado por M3 no dia 11 do cenário EN, na primeira repetição | 0,78 | 0,776906 | igual | sim |
| N1-18 | ctx:2479 | phi estimado por M3 no dia 7 do cenário DN, na primeira repetição | 0,47 | 0,471638 | igual | sim |
| N1-19 | ctx:2479 | phi estimado por M3 no dia 8 do cenário DN, na primeira repetição | 0,05 | 0,0514585 | igual | sim |
| N1-20 | ctx:2480 | M2 no último dia do cenário EN, na primeira repetição | 0,43 | 0,431307 | igual | sim |
| N1-21 | ctx:2481 | efeito verdadeiro no último dia do cenário EN, na primeira repetição | 0,16 | 0,15805 | igual | sim |
| N1-22 | ctx:2481 | M2c no último dia do cenário EN, na primeira repetição | 0,23 | 0,228501 | igual | sim |
| N1-23 | ctx:2481 | M3 no último dia do cenário EN, na primeira repetição | 0,27 | 0,26811 | igual | sim |
| N1-24 | ctx:2381 | M3 no dia 30 do cenário DQ no acompanhamento diário (figuras) | 0,238 | 0,237554 | igual | sim |
| N1-25 | ctx:2381 | M3 no dia 30 do cenário DQ na repetição 0 (tabelas) | 0,229 | 0,228582 | igual | sim |
| N1-26 | ctx:2435 | menor média das estimativas dos modelos com tau constante (DC e EC) | 0,249 | 0,248675 | igual | sim |
| N1-27 | ctx:2435 | maior média das estimativas dos modelos com tau constante (DC e EC) | 0,250 | 0,249731 | igual | sim |
| N1-28 | ctx:2578 | menor viés de M1 no último dia entre os cenários | -0,010 | -0,00980273 | igual | sim |
| N1-29 | ctx:2578 | maior viés de M1 no último dia entre os cenários | 0,010 | 0,00997591 | igual | sim |
| N1-30 | ctx:2578 | menor viés de M3 no último dia entre os cenários | -0,005 | -0,00512866 | igual | sim |
| N1-31 | ctx:2578 | maior viés de M3 no último dia entre os cenários | 0,003 | 0,00270751 | igual | sim |
| N1-32 | ctx:2579 | menor viés de M2 e M2c no último dia entre os cenários | -0,024 | -0,0244167 | igual | sim |
| N1-33 | ctx:2579 | maior viés de M2 e M2c no último dia entre os cenários (o texto imprime 0) | 0,000 | 0,000252489 | igual | sim |
| N1-34 | ctx:2603 | viés de M2 no cenário DQ | -0,024 | -0,0240957 | igual | sim |
| N1-35 | ctx:2603 | viés de M2c no cenário DQ | -0,024 | -0,0242041 | igual | sim |
| N1-36 | ctx:2468 | quanto a REQM de M3 fica acima (%) da do espaço de estados com tau constante nas mesmas repetições, em DC e EC (cerca de 35%): menor e maior valor | 35 | 33,9414 a 34,9722 | faixa_contem | sim |
| N1-37 | ctx:2469 | menor cobertura (%) de M3 nos cenários de efeito constante | 94,5 | 94,5 | igual | sim |
| N1-38 | ctx:2469 | maior cobertura (%) de M3 nos cenários de efeito constante | 96,5 | 96,5 | igual | sim |
| N1-39 | ctx:2621 | menor mediana de phi nas repetições com erro de tau_bar acima de 0,10 (DQ, EN e EQ) | 0,91 | 0,906468 | igual | sim |
| N1-40 | ctx:2621 | maior mediana de phi nas repetições com erro de tau_bar acima de 0,10 (DQ, EN e EQ) | 0,94 | 0,944252 | igual | sim |
| N1-41 | ctx:2622 | menor mediana de phi no conjunto das repetições (DQ, EN e EQ) | 0,68 | 0,679386 | igual | sim |
| N1-42 | ctx:2622 | maior mediana de phi no conjunto das repetições (DQ, EN e EQ) | 0,85 | 0,853087 | igual | sim |
| N1-43 | ctx:2622 | repetições do cenário DN com erro de tau_bar acima de 0,10 | 10 | 10 | igual | sim |
| N1-44 | ctx:2622 | mediana de phi nessas repetições do cenário DN | 0,78 | 0,776478 | igual | sim |
| N1-45 | ctx:2623 | menor mediana do desvio-padrão informado para tau_bar nas repetições com erro acima de 0,10 (DQ, EN e EQ) | 0,04 | 0,0425026 | igual | sim |
| N1-46 | ctx:2623 | maior mediana do desvio-padrão informado para tau_bar nas repetições com erro acima de 0,10 (DQ, EN e EQ) | 0,06 | 0,0641204 | igual | sim |
| N1-47 | ctx:2623 | menor mediana do desvio-padrão informado nas demais repetições (DQ, EN e EQ) | 0,03 | 0,029818 | igual | sim |
| N1-48 | ctx:2623 | maior mediana do desvio-padrão informado nas demais repetições (DQ, EN e EQ) | 0,04 | 0,0362105 | igual | sim |
| N1-49 | ctx:2624 | intervalos de 95% que contêm tau_bar entre as repetições com erro acima de 0,10 (seis cenários) | 5 | 5 | igual | sim |
| N1-50 | ctx:2624 | repetições com erro de tau_bar acima de 0,10 (seis cenários) | 67 | 67 | igual | sim |
| N1-51 | ctx:2631 | ajustes de M3 (%) com phi no limite inferior da busca, nos seis cenários (também em ctx:2260) | 9 | 8,58333 | igual | sim |
| N1-52 | ctx:2632 | ajustes de M3 (%) com phi no limite inferior no cenário DC | 21 | 21 | igual | sim |
| N1-53 | ctx:2632 | ajustes de M3 (%) com phi no limite inferior no cenário EC | 24,5 | 24,5 | igual | sim |
| N1-54 | ctx:2634 | média do espaço de estados com tau constante no último dia, cenário EN | 0,297 | 0,296994 | igual | sim |
| N1-55 | ctx:2635 | média do efeito acumulada até o último dia, cenário EN | 0,300 | 0,299961 | igual | sim |
| N1-56 | ctx:2636 | cobertura (%) de tau_bar pelo intervalo do espaço de estados com tau constante, cenário EN | 54 | 54 | igual | sim |
| N1-57 | ctx:2635 | quanto essa média fica acima de tau_bar (%) | 19 | 18,7975 | igual | sim |
| N1-58 | ctx:2636 | erro-padrão de Monte Carlo dessa cobertura (pontos percentuais) | 5 | 4,98397 | igual | sim |
