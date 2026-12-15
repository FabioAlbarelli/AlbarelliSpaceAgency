# ASA Flight Control v0.3.2.1 · Physics Calibration & Operational Reliability

14/12/2026 · base c341f27 · Kerbin · ASA Explorer IIb Rev. 01. A previsão original passou em cinco dos seis critérios experimentais. Falhou em Max Q. O refinamento retrospectivo reduziu esse erro, mas perdeu precisão de trajetória. Manter o perfil medido como fonte preferencial e a reconstrução como experimento opcional.

## Proveniência

Foram consultados os 13 CSVs da raiz local, previsões, inspeções e diário manual. SHA-256 conferidos antes e depois. Os dados brutos permanecem locais.

| Evidência | ID | SHA-256 |
|---|---|---|
| [ASA-006](../../missions/ASA-006.md) | 2d97d1d48e784d56935977e629c4e3a0 | 20d91aed90e88f19d708d358ae8914f189df5800eb6fbdb33b9e23067b3b4ddc |
| [ASA-007](../../missions/ASA-007.md) | 687d7a87ead3431f80d8239d09f29efd | 060bb4c325d78be34c7d04d883cad6ac8009d910290027c600c136fac8e0422f |
| Previsão v0.3.2 de 21:48:49,629 UTC | 116f1435ace14ab59eaecbbcf86ab128 | 7b02239189a176a142407da9db6d413669821eab5fdf9486fc0f06eb782c28e2 |

### ASA-006

O voo de teste foi relatado pela direção. O único arquivo identificado cobre 21:27:20,516–21:29:39,305 UTC, UT 3.648,27–3.787,09 s. Todas as 695 amostras são pre_launch, MET 0, estágio 3, empuxo zero, Mk16 recolhido, 4.317,50 kg, ASL 70,106275–70,106279 m e velocidade máxima residual de 0,000715 m/s. Sem ausências ou intervalos acima de 0,5 s. Medianas 0,20 s, máximos UTC 0,221 e UT 0,22 s, 5,0004 Hz em tempo civil. Inspeção de 3,634 s com UT 3.648,35–3.651,97. Sem evidência atribuível de ignição, queima, máximos em voo, separação, pouso ou recuperação. O plano anterior continua arquivado separadamente.

### ASA-007 · sequência observada

O comandante informa Jebediah, Swivel a 100%, SAS ligado, RCS desligado, voo vertical sem curva intencional e recuperação da tripulação. O diário de controle tem nove entradas, inclusive liberação às 21:56:34,760 UTC em MET zero. Não demonstra acionamento dos estágios pelo backend.

| MET (s) | Evidência no CSV |
|---|---|
| 0 → 0,10 | Último registro anterior às 22:00:13,748 UTC (UT 5.621,3086, massa 4.317,5 kg). Primeiro empuxo às 22:00:13,965 (UT 5.621,5086, estágio 2, 168.382,45 N). Ignição entre leituras. |
| 21,70 | Último empuxo positivo, LF 1,0724 e oxidante 1,3107 unidades. Pico q e norma de aceleração de 52,33613 m/s². |
| 21,90 | Primeiro zero de ambos os propelentes e empuxo, massa 2.817,50 kg. Velocidade máxima de superfície 793,98007 m/s e vertical 793,9654 m/s. |
| 34,22 | ASL 16.630,15 m, AGL 16.562,68 m, velocidade 626,45 m/s, vertical 626,41 e horizontal 7,40. Pitch 89,76°, q 15.410,26 Pa, 2.817,50 kg, sem empuxo ou propelentes principais, monopropelente 10. Apoastro instantâneo 38.620,70 m. |
| 103,76 | Maior ASL amostrada 37.836,59314 m, dentro da faixa exploratória de 31.620–40.120 m. |
| 104,16 → 104,36 | Última amostra intacta e primeira separada. Estágio 2 → 1 e 1.050 kg. O pico precedeu a detecção em 0,60 s. |
| 104,56 → 105,76 | Mk16 recolhido, estágio 1 → 0 em 105,56, armado em 105,76. |
| 175,54 / 246,12 / 332,07377 | Semiaberto, aberto e cortado. |
| 331,27377 → 331,67377 | Última leitura em voo 5,42282 m/s, vertical −5,42282. Primeiro landed a 0,00719 m/s. Contato entre amostras, velocidade exata desconhecida. |

Os dois acionamentos de Espaço por confusão com pausa são relato do comandante. As transições delimitam efeitos, sem timestamp das teclas. A recuperação antes de parar manualmente a coleta também é relato. O CSV termina com CRLF e colunas íntegras, landed, MET 605,99377, 1.050 kg, 0,009392 m/s, paraquedas cortado, sem campos marcados ausentes. Sem prova de fechamento manual, troca de cena, mudança de veículo, hora da recuperação ou comportamento do coletor após a última linha. A ordem inconsistente entre navegador e KSP identificada pelo comandante motivou o [protocolo de fatores humanos](../../docs/operations/standard-operating-procedures.md).

## Comparação prospectiva da v0.3.2

Δ = previsão − observado. Percentual absoluto sobre observado. Duração operacional entre primeiro positivo e primeiro zero, incerteza de amostragem aproximadamente 21,6–22,0 s. O consumo é a diferença de massa antes da separação.

| Indicador | Previsto | Observado | Δ | Absoluto | Erro % | Limite e resultado |
|---|---:|---:|---:|---:|---:|---|
| Queima s | 21,89468 | 21,80 | +0,09468 | 0,09468 | 0,434 | 0,5 s dentro |
| Velocidade m/s | 791,3068 | 793,9801 | −2,6733 | 2,6733 | 0,337 | 5% dentro |
| ASL m | 35.482,551 | 37.836,593 | −2.354,042 | 2.354,042 | 6,222 | 10% dentro |
| Tempo ao pico ASL s | 99,7381 | 103,76 | −4,0219 | 4,0219 | 3,876 | 5 s dentro |
| Max Q Pa | 96.033,378 | 127.025,758 | −30.992,380 | 30.992,380 | 24,399 | 20% fora |
| Cobertura dinâmica % | 100 | 100 | 0 | 0 | 0 | ≥95% dentro |
| Propelentes kg | 1.500 | 1.500 | 0 | 0 | 0 | sem limite |
| MET Max Q s | 21 | 21,70 | −0,70 | 0,70 | 3,226 | sem limite |
| MET pico de velocidade s | 21,89468 | 21,90 | −0,00532 | 0,00532 | 0,024 | abaixo da resolução |

A aceleração nominal de 47,87027 m/s² é inercial. A norma histórica deriva de Flight em referencial rotativo e inclui gravidade. A diferença aparente de −4,466 m/s² não isola erro físico. Os 2.056,50 m de alcance previstos em 180 s já pertencem a configuração divergente. Perda de 333,832 m/s por arrasto não tem observação direta.

### Resíduos por MET

Das 10.731 linhas, 8.586 anteriores ao voo, 1.459 flying e 686 landed. Análise padrão 0–180 s, 517 pares antes da separação, 374 excluídos por configuração, 1.254 fora do intervalo. Sem deslocamento temporal ajustado. Interpolação apenas da previsão até o tempo de cada medição, empuxo unilateral no corte. Viés é a média de Δ e RMSE a raiz da média de Δ². Sem preencher intervalos. Amostras com mais de 2 s sem callback são excluídas por canal. Das 109 amostras propulsadas esperadas, 109 úteis para dinâmica, 108 com inventário completo. Três ausências transitórias de componentes na sessão.

| Canal | N | Excluídas adicionais | Viés | RMSE |
|---|---:|---:|---:|---:|
| ASL m | 517 | 0 | −849,09 | 1.180,31 |
| Superfície m/s | 517 | 0 | −21,38 | 27,20 |
| Vertical m/s | 517 | 0 | −23,46 | 28,43 |
| q Pa | 517 | 0 | −2.713,68 | 7.211,31 |
| Massa kg | 119 | 398 | +2,53 | 2,65 |
| Empuxo N | 119 | 398 | +2.407,97 | 2.748,73 |
| TWR | 119 | 398 | +0,0702 | 0,0824 |
| Arco de superfície m | 517 | 0 | +36,12 | 53,92 |

## Pressão dinâmica

Flight.dynamic_pressure do cliente kRPC 0.8 fornece Pa, q = ρv_ar²/2. O modelo subtrai rotação planetária da velocidade inercial. Em MET 21,00 s o modelo original tinha 7.399,790 m, 749,245 m/s, 0,342141 kg/m³ e pressão estática de 26.171,10 Pa. O pico observado em 21,70 s ocorreu a 7.816,991 m e 786,7685 m/s. A inspeção amostrou 0°, 0° em UT 3.797,77–3.801,31. Cenário a −0,0972°, −74,5577°. O primeiro intervalo de interpolação abrange 0–17.500 m.

Decomposição condicional em Pa, sem fator empírico. Partindo de 127.025,76, supor ar solidário implica densidade equivalente 0,410419 kg/m³. Na mesma altitude e velocidade, a densidade do modelo 0,319612 leva a 98.920,78 (−28.104,98). A pressão estática calculada de 24.247,98 também é inferior aos 27.519,59 Pa registrados. Usando a densidade interpolada no tempo do modelo a 7.935,90 m, q passa a 97.026,73 (−1.894,05). Com velocidade prevista de 782,027 m/s e interpolação da série q chega a 95.849,54 (−1.177,19, inclui discretização). Escolher o máximo previsto acrescenta 183,84 Pa.

A discrepância do perfil equivalente domina sob essa hipótese. O CSV antigo não mede diretamente densidade, velocidade verdadeira do ar, temperatura, Mach ou incidência. Efeitos locais, vento, callbacks assíncronos e resolução da física do jogo permanecem possíveis. A repetição de cerca de −24,4% na ASA-003 e ASA-007 não prova causa única.

### Estudo retrospectivo posterior à ASA-007

Mesma configuração e CdA 0,445 m². Malha de cinco níveis medida, malha de 41 reconstruída da ASA-003 e dos nós originais conforme [método](../../docs/model-calibration.md). Passo nominal 0,25 s. Apenas trecho compatível.

| Níveis e método | Max Q Pa | Velocidade m/s | ASL m | Tempo ASL s | RMSE q Pa |
|---|---:|---:|---:|---:|---:|
| 5 log original | 96.033 | 791,31 | 35.483 | 99,74 | 7.211 |
| 5 linear | 157.563 | 679,38 | 22.960 | 78,10 | 9.363 |
| 5 monotônico | 128.750 | 719,24 | 28.107 | 87,95 | 2.208 |
| 41 linear | 116.893 | 761,16 | 31.972 | 94,28 | 2.391 |
| 41 monotônico | 116.667 | 762,42 | 32.120 | 94,52 | 2.461 |
| 41 log experimental | 116.149 | 762,74 | 32.157 | 94,57 | 2.516 |

41 log reduz erro de q para 8,563% com pico em 21,895 s. O máximo global de 120.473 Pa em 180 s daria 5,16% indevidamente. Teste de regressão impede essa mistura. Velocidade piora para 3,934%, ASL para 15,011%, tempo para −9,186 s. RMSE de velocidade sobe a 62,22 m/s e ASL a 3.058,58 m. A queima permanece 21,895 s. Medianas CdA inferidas em 18 janelas propulsadas da ASA-003 e 19 da ASA-007 foram 0,3636 e 0,4932 m². Não há suporte para universalizar ou ajustar curvas de Mach, incidência e estágio.

Com passos 0,5 / 0,25 / 0,125 s os picos log originais foram 96.033,38 / 96.033,38 / 96.035,77 Pa e os reconstruídos 116.148,77 / 116.148,50 / 116.148,58 Pa. A diferença de integração não explica o desvio. No corpo sintético de teste com ρ=(1−h/H)³ e 1.001 sondagens, erros máximos de densidade para 5 / 41 / 81 nós foram 0,04104 / 0,000462 / 0,000116 em linear, 0,02097 / 0,000231 / 0,0000582 em log e 0,003067 / 0,00000300 / 0,000000375 em monotônica. Critério de redução sucessiva e erro abaixo de 0,002 em 41 nós. Não equivale a medir Kerbin.

## Desempenho e interface

UTC 21:29:50,012–22:15:41,556 e UT 3.797,72858–6.227,4223. Frequências médias 3,8996 Hz UTC e 4,4162 Hz UT, medianas de intervalo 0,20 s. Nove lacunas UTC acima de 0,5 s, maior 165,402 s. Em UT foram 49, maior 1,72 s. Longos intervalos civis com UT quase estática são compatíveis com pausa. MET mede tempo de missão e ficou zerado em solo. Sem prova de falha de enlace nesses períodos.

Inspeções de 3,561 s em solo, 3,581 s em subida e 2,362 s junto à transição final. Nos intervalos UT arredondados 3.797,77–3.801,31, 5.621,69–5.625,27 e 5.727,05–5.727,27 houve 14, 18 e 2 registros. Na subida os 17 intervalos ocuparam 3,409 s civis (4,99 Hz). Não há inspeção persistida específica do estágio 1 nem medidas de FPS ou controle experimental para atribuir impacto. Perfil detalhado e cinco novos sinais passivos ainda exigem ensaio de desempenho.

A massa de 1.050 kg persiste em 1.628 registros depois da separação. A filtragem gráfica eliminava 1.619 marcados antigos e deixava nove. A interface agora separa esses valores com pontos cinza. O gráfico de alcance só recebia previsões. Agora deriva o arco mínimo desde a origem por latitude, longitude e raio, com aviso na falta de coordenadas. A aba Engenharia preserva faixas exploratórias, compara versões e expõe tabela, limites editáveis, eventos, área incompatível, resíduos, cobertura e intervalo MET. As lacunas interrompem linhas. Coletor único, previsão em processo separado, sem atuação adicional.

## Validação e parecer

- Automatizada local. 71 testes Python aprovados, pip check íntegro, TypeScript e Vite compilados, 11 testes Playwright em Edge aprovados. Versão do pacote npm 0.3.2-1 para SemVer. A criação de link físico falhou no sandbox Windows. A gravação agora usa renomeação sem substituir destino no Windows e teste de colisão. A leitura do histórico ultrapassou o prazo em uma rodada de interface. O teste passou com espera limitada ampliada.
- Histórico local. Reprodução integral da previsão original, inspeção, segmentação, lacunas, massa, cronologia e regressão do pico fora do intervalo. O teste histórico opcional depende dos arquivos privados.
- Ao vivo. A conexão passiva local foi recusada (10061). Nenhum novo voo, comando ao KSP ou modificação de campanha. As três inspeções da ASA-007 têm cinco níveis. Pendente perfil posicional real de 41 níveis, sincronismo, FPS e comportamento na recuperação.
- Próximo experimento proposto. [ASA-008](../../missions/plans/ASA-008.md) a 80%, previsões congeladas antes da ignição. A interface matemática já permite avaliar cenários isolados, comparar resultados e consultar qualidade e incertezas. Insuficiente para certificar segurança ou prever cumprimento contratual. Último relato mantém pendentes Swivel em voo sobre Kerbin entre 57–63 km e 210–400 m/s e TD-12 via estágio em solo. Nenhum resultado novo confirmado. Sem avanço para v0.3.3, PID, supervisor ou execução autônoma.
