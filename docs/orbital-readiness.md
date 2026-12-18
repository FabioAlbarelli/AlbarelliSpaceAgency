# Preparação orbital · v0.3.3.1

**Engenharia → Preparação orbital** apresenta um estudo offline fixado à [configuração do Explorer III Rev. 01](../vehicles/ASA-Explorer-III-01.md). A rota local GET /api/readiness/asa-011 aceita periapsis em metros ASL de 0 até abaixo de 70.000 e buffer entre 0 e 2.000 m/s. Não lê a nave, não grava previsões de voo e não autoriza operações. Os limites do formulário são de cálculo, sem significado de segurança.

## Balanço reproduzível

src/readiness.py usa a massa de plataforma e as peças de projeto. Um FL-T200 contém 90 unidades de combustível e 110 de oxidante, a 5 kg por unidade. São 1.000 kg por tanque. O conjunto descartado em 3 soma 1.250 kg de motor, 750 kg de tanques secos, 40 kg de aletas e 40 kg de desacoplador. A massa final de 3.390 kg inclui o conjunto superior esgotado e a cápsula. O mono e o ablator não alimentam os motores.

| Ativação | Inicial kg | Consumo kg | Final kg | Descarte kg | Isp vácuo / 1 atm s | Δv vácuo m/s | Queima ideal s |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 · Reliant | 15.470 | 6.000 | 9.470 | 2.080 | 310 / 265 | 1.491,98 | 76,00 |
| 2 · Swivel | 7.390 | 4.000 | 3.390 | 0 | 320 / 250 | 2.445,54 | 58,38 |

Referências de peças stock locais liquidEngineLV-T30_v2, liquidEngineLV-T45_v2, fuelTankT200, basicFin e Decoupler_1. Empuxos máximos no vácuo de 240 e 215 kN. Vazão Fvac/(g₀ Ispvac) constante, g₀ de 9,80665 m/s². Isp interpolado linearmente entre 0 e 1 atm. Empuxo igual a vazão × g₀ × Isp. TWR apenas do Reliant a 1 atm de 1,3519, com gravidade μ/R². Δv = g₀ Isp ln(m inicial/m final). Cenários a pressão constante dão totais de 3.937,52 m/s no vácuo e 3.185,98 m/s a 1 atm. Ambos supõem consumo integral e alimentação isolada. Não incluem perdas, transferência entre tanques, atraso ou sobreposição de estágios.

## Órbita e desórbita

Parâmetros de Kerbin conferidos no catálogo histórico local, R = 600.000 m e μ = 3,5316 × 10¹² m³/s². Meta equatorial prógrada, azimute leste de π/2 rad, raio de 700.000 m. Velocidade circular inercial √(μ/r) = 2.246,14 m/s. A diferença entre o orçamento e essa velocidade não é margem de inserção. A rotação do corpo, o local de partida e a trajetória determinam o estado de chegada. A latitude inicial do CSV é aproximadamente −0,0972°, fora do equador exato.

Um impulso retrógrado tangencial ideal em órbita circular para um periastro hipotético de 30 km ASL custa 59,91 m/s. Cálculo de vis-viva com ra no ponto do impulso, rp no periastro e semieixo (ra+rp)/2. Reserva de massa = 3.390 × (exp(Δv reservado/(g₀ × 320)) − 1). São 65,34 kg no caso ideal, ou 177,22 kg com 100 m/s adicionais. Estes exemplos pressupõem o Swivel ainda acoplado e capaz de reacender. Não há aprovação do periastro nem do acréscimo. A atmosfera altera o percurso após a entrada.

## Limites do preditor

| Aspecto | Suporte atual e lacuna |
|---|---|
| Combustível e descarte | O orçamento encadeia queimas e descarte seco. A propagação anterior usa um motor, um estoque acessível e um descarte prescrito após corte. Permanece a recusa de propulsão multimotor no formulário de trajetória. |
| Troca de motor e ambiente | O orçamento alterna motores em cenários de pressão constante. O integrador de trajetória varia a pressão para um motor, sem troca de estágio propulsivo. |
| Curva gravitacional | A rampa angular existente é prescrita no referencial local. Não acompanha automaticamente o prógrado nem resolve estabilidade, atitude ou autoridade de controle do Reliant. |
| Circularização | O modo orbital inicializa uma condição circular ideal. Faltam estado real de chegada, custo vetorial e propagação da queima finita de inserção. |
| Desórbita | Reserva ideal em dois corpos. Faltam contingências, reignição comprovada, alimentação e janela de retorno. |
| Reentrada | Sem fluxo térmico, consumo de ablator, orientação protegida, sustentação ou dispersão de pouso. A previsão vertical de recuperação do Explorer IIb não foi transferida ao III. |

O motor de trajetória continua na versão matemática anterior para preservar reprodutibilidade. A versão de aplicação 0.3.3.1 acrescenta um cálculo independente, sem PID ou atuação.
