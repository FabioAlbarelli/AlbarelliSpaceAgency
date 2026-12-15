# Calibração exploratória com o histórico do KSP

## Dados e exclusões

src/calibration.py lê CSVs locais sem reescrevê-los. Para esta análise usamos o corpo da inspeção ASA-005, sessão 479fcc9c2de649acb2d0b3eef6965507. Os UUIDs abreviados abaixo remetem às fichas de missão.

| Série | ASL máxima (m) | MET do pico (s) | Máxima de superfície na subida (m/s) | Máxima vertical (m/s) | q máximo na subida (Pa) | Arco até o pico (m) |
|---|---:|---:|---:|---:|---:|---:|
| [ASA-001](../missions/ASA-001.md) 8bc7 | 9.326 | 60,34 | 340,4 | 340,4 | 34.811 | 80 |
| [ASA-002](../missions/ASA-002.md) 7715 | 4.986 | 33,44 | 304,0 | 304,0 | 44.510 | 51 |
| [ASA-003](../missions/ASA-003.md) 3092 | 37.803 | 103,34 | 790,3 | 790,1 | 127.021 | 2.118 |
| [ASA-004](../missions/ASA-004.md) e94e | 8.228 | 52,60 | 416,4 | 328,9 | 71.936 | 11.194 |

O arco parte da primeira amostra flying. Na ASA-001 o segmento começa em MET 0,72 s. O motor sólido é referência descritiva. O pitch da 0.1.0 usa o frame do astro e não entra na reconstrução. Os segmentos em solo, a série de descida a5d5 e os arquivos secundários da ASA-003 não foram concatenados à subida. ASA-005 ficou em solo. A inspeção atribuiu 40 kg à cápsula, com 10 unidades de MonoPropellant. Os 1.500 kg de LiquidFuel e Oxidizer, 40 kg de monopropelente e 2.777,5 kg secos fecham 4.317,5 kg. A carga elétrica não adicionou massa.

Somente registros flying. As leituras transitórias em solo de 9.000, 11.000 ou 13.000 kg não entram. Para ajustar arrasto usamos blocos de cinco intervalos consecutivos até a máxima ASL. Exigir dados finitos, sem missing, sem stale nos campos necessários, avanço de UT e UTC positivo até 0,5 s e diferença entre incrementos de MET e UT abaixo de 0,03 s. Rejeitar ganho de massa ou perda acima de 25 kg por intervalo, inclusive separações. Para evitar divisão mal condicionada exigir velocidade positiva, vertical ≥40 m/s, q ≥2.000 Pa e empuxo ≥10.000 N. São filtros para estas missões, sem validade universal.

## Reconstrução histórica

Nos blocos aceitos, integrar por trapézios a aceleração vertical aproximada F sen(pitch)/m − μ/r² e o fator q v_vertical/(m v). Subtrair da primeira integral o incremento vertical medido e dividir pela segunda. A mediana fornece uma área de arrasto efetiva. O método utiliza empuxo, atitude, massa e pressão dinâmica observados. Absorve erros de sincronização, curvatura, rotação, sustentação e variação de Cd. Nenhum comando ausente foi preenchido.

| Papel | Missão | Blocos | Mediana CdA (m²) | RMS do resíduo de Δv vertical em m/s com 0,445 m² |
|---|---|---:|---:|---:|
| Calibração | ASA-002 | 5 | 0,527 | 0,94 |
| Calibração | ASA-003 | 18 | 0,364 | 5,24 |
| Verificação separada | ASA-004 | 12 | 0,839 | 3,44 |

Para o cenário de referência, média com pesos iguais das duas primeiras medianas, arredondada a 0,445 m². A verificação inclinada da ASA-004 deu valor muito superior. O intervalo de sensibilidade de Cd de ±25% não cobre essa divergência. Não há coeficiente validado para qualquer trajetória. Reproduzir com analyze(caminho, mundo, .445). A soma de intervalos aceitos com empuxo positivo na amostra esquerda foi 8,42, 21,60 e 15,20 s respectivamente, incluindo queimas múltiplas e excluindo lacunas. Não representa duração contínua exata.

## Cenário retrospectivo do Explorer IIb

Aplicar o cenário da [proposta ASA-006](../missions/plans/ASA-006.md) à ASA-003, sem importar comandos durante a propagação. É uma comparação retrospectiva com uma série usada no ajuste. Não há separação no modelo, enquanto o histórico indica separação em MET 45,22 s. A atitude vertical prescrita também não reproduz a deriva observada.

| Grandeza | Cenário | ASA-003 | Diferença aproximada |
|---|---:|---:|---:|
| Apogeu ASL (m) | 35.498 | 37.803 | −2.305 |
| Tempo (s) | 99,76 | 103,34 | −3,58 |
| Velocidade máxima de superfície (m/s) | 791,46 | 790,31 | +1,15 |
| Máxima vertical (m/s) | 791,44 | 790,09 | +1,35 |
| q máximo (Pa) | 95.969 | 127.021 | −31.052 |
| Arco até a máxima ASL (m) | 1.047 | 2.118 | −1.071 |
| Fim da queima principal (MET s) | 21,89 | primeiro zero 21,94 | −0,05 |
| Massa após esgotamento (kg) | 2.817,5 | 2.817,5 | 0 |

residuals(linhas, resultado, 21.7) interpola a previsão no MET observado sem deslocamento ajustado. Em 107 amostras anteriores ao corte, os erros quadráticos médios em raiz foram 68,75 m de ASL, 10,22 m/s de velocidade, 10,27 m/s de velocidade vertical, 2,77 kg, 2.908 N de empuxo e 10.815 Pa de pressão dinâmica. O viés de q foi −5.685 Pa. Comparar com um perfil de 41 níveis antes de atribuir a diferença exclusivamente ao arrasto. A previsão independente só poderá ser avaliada depois de outro voo.

## Revisão 0.3.2.1

Manter os parâmetros históricos de cada previsão. O bloco inputs.calibration registra versão, CdA inicial em m², estágio, método, origem, número de níveis e contexto térmico. Cenário mantém Cd, área e área seguinte. O CdA de 0,445 m² continua uma hipótese específica do Explorer IIb Rev. 01. As medianas inferidas em janelas propulsadas de aproximadamente 1 s variam de 0,364 na ASA-003 a 0,493 na ASA-007. O método integra empuxo vertical menos gravidade e compara com Δv vertical, dividindo pelo impulso de q projetado por unidade de área e massa. Sensível a ruído, direção, rotação e sincronismo. Sem séries independentes de Mach e incidência, não justificar tabela por regime. Excluir separação e paraquedas.

Calibração inicial ASA-002/003. Opção asa003 restrita à malha de referência de Kerbin. Na subida do estágio 2 da sessão 30928dd5, exigir continuidade, velocidade superior a 100 m/s, pressão e componente vertical positivas. Medianas em faixas de 500 m com pelo menos duas leituras de altura, pressão estática e 2q/v². As 34 medianas entre 359 e 17.202 m complementam os nós originais. Reamostragem logarítmica a cada 1.750 m. Acima de 17.500 m não há informação adicional. A hipótese de ar solidário limita validade. Não usar em ambientes modificados.

ASA-007 é prospectiva só para 116f1435. A investigação posterior é retrospectiva, inclusive a seleção de alternativas com base nos erros. Não substituir o padrão. A ASA-008 deverá ser independente. Ver [resultados e regressões](../entregas/Codex/physics-calibration-v0.3.2.1.md).
