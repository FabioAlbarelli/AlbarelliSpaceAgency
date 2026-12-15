# Dinâmica de voo · modelo 0.3.2

O núcleo em src/dynamics.py recebe World, Craft e Scenario imutáveis, sem rede, interface, acesso a arquivos ou conexão com o jogo. O adaptador de inspeção congela os valores consumidos. As unidades internas são SI e radianos. As grandezas são do simulador KSP.

## Referencial e estado

A origem é o centro do astro, em base não rotativa alinhada à base rotativa no instante inicial. X cruza o meridiano zero, Y aponta para norte e Z para 90° leste na época zero. A transformação segue as [convenções de referenciais](architecture/reference-frames.md). Longitude geográfica é atan2(z,x) − ωt, normalizada módulo 2π. Usa-se o negativo da componente Y da velocidade angular do corpo, pela convenção observada do kRPC. O escalar de rotação é a alternativa quando não há vetor. Supõe-se eixo polar constante. Não há hipótese de lançamento a leste.

A posição inicial tem norma R+h. O azimute parte do norte em direção ao leste. No lançamento, a velocidade inicial é a soma das componentes indicadas no solo com (−ωz,0,ωx). No modo orbital a velocidade informada já é inercial. O modo circular usa √(μ/r). A direção de empuxo segue a vertical radial local ou desvia dela segundo uma rampa linear até o ângulo prescrito, no azimute escolhido. Não representa realimentação nem movimento angular da nave.

Cada amostra registra segundos desde a origem, posição e velocidade inerciais, massa, combustível utilizável, direção, estágio e regime do motor. Os campos met e ut da curva simulada são tempo relativo para gráficos, sem vínculo com o relógio do jogo. O alcance é a distância de grande círculo entre o ponto inicial e a projeção do ponto corrente no astro em rotação. Não é o comprimento do caminho.

## Equações

Para posição **r**, velocidade **v**, direção unitária **n**, empuxo F, arrasto D e velocidade relativa ao ar **u**,

    d r/dt = v
    d v/dt = −μ r/|r|³ + (F/m)n − (D/m) u/|u|
    u = v − (−ωz, 0, ωx)
    q = ρ |u|² / 2
    D = q Cd A
    d perda/dt = D/m

Arrasto nulo para velocidade relativa zero. O modelo esférico de dois corpos incorpora curvatura e gravidade variável. A atmosfera gira com o corpo sem vento. A aceleração máxima é a norma da derivada inercial da velocidade, diferente de F/m e da carga percebida. A perda é uma integral escalar em m/s. TWR usa a gravidade local μ/r².

## Ambiente

Interpolação logarítmica por trechos para pressão e densidade positivas, linear junto a valores zero. A partir do topo, pressão e densidade são zero. Um corpo explicitamente sem atmosfera não precisa de perfil. Não converter falta de dados em vácuo. Preferência para densidade por posição. A consulta por altitude é alternativa estimada.

Cinco níveis não resolvem bem a baixa atmosfera. Na [comparação histórica](model-calibration.md) a pressão dinâmica tem resíduos relevantes. A inspeção detalhada opcional usa 40 intervalos no astro atual e mantém a coordenada adicional solicitada. Demais astros conservam quatro intervalos. Executa na thread de inspeção existente, sem alterar os streams. As coordenadas do perfil são fixas durante a propagação. Uma malha mais densa não resolve clima ou mudanças de local.

Mach só aparece se o operador informar γ maior que 1 e houver pressão e densidade positivas, assumindo gás ideal com a² = γp/ρ. A função drag_area recebe instante, Mach e incidência e seleciona Cd vezes a área da configuração. Cd é uma hipótese por simulação. A curva dependente de Mach e ângulo de ataque ainda não foi identificada. Sem sustentação, aquecimento, limites estruturais, estabilidade ou validação de reentrada.

## Propulsão

A versão aceita um motor caracterizado para o voo propulsado. Os estados de atividade e os propelentes originais ficam no registro. A ativação em t=0 é hipótese explícita da simulação. Nunca escreve no jogo. No modo orbital todo o veículo é massa balística. A alimentação limita-se ao estoque dos recursos reconhecidos multiplicado pela fração acessível declarada. Massa restante é transportada. Não há inferência de rede de alimentação nem de misturas limitantes.

O empuxo disponível observado já inclui o limitador. Para potência f em [0,1], g₀ = 9,80665 m/s² e Isp em segundos,

    vazão = f F_ref / (g₀ Isp_ref)
    Isp(p) = Isp_vácuo + (Isp_ref − Isp_vácuo) min(1, p/p_ref)
    F = vazão g₀ Isp(p)
    dm/dt = −vazão

O ponto de referência usa pressão ASL do perfil de origem para inspeção a até 500 m de altitude conhecida. É uma aproximação. Não extrapolar motores inspecionados no vácuo para atmosferas sem referência. Isp de vácuo ausente conserva o de referência com aviso. Motor fixo requer potência integral até esgotamento. Motor modulável aceita uma mudança de potência e corte. Não se presume reignição ou acionamento de outro motor. A separação opcional remove massa inerte declarada, decrementa o índice e troca a área após o fim da propulsão. Não há abertura automática de paraquedas.

## Integração

Runge–Kutta clássico de quarta ordem com passo limitado pelos eventos de potência, esgotamento, descarte e fim. A vazão constante no trecho permite dividir o passo na massa exata. À esquerda de uma descontinuidade preserva-se a força anterior. A interseção com a esfera é refinada por 32 bisseções. Perda de sinal da velocidade radial positiva identifica o apogeu por interpolação. A altura máxima usa a malha amostrada. Cruzamentos da atmosfera são interpolados. Picos rápidos podem passar entre amostras. A confirmação numérica compara passo base e metade dele. Consulte [validação](simulation-validation.md).

## Atmosfera 0.3.2.1

World aceita interpolation. A inspeção detalhada usa H/40 entre zero e o teto H do corpo, com nível adicional se a altitude pedida estiver fora da malha. Congelamos alturas, densidades posicionais (alternativa por altitude marcada), pressões, temperaturas disponíveis na malha consultada, local e UT da inspeção. Temperatura contextual não entra novamente na densidade. Perfil local e estático, sem evolução térmica ou vento. Para modificação planetária medir de novo. Vácuo acima do teto ou sem atmosfera.

Para fração f entre nós, linear pondera y por 1−f e f. Log pondera ln(y) e exponencia, com transição linear quando há zero. Monotônica usa Hermite cúbica com inclinações harmônicas ponderadas pelos intervalos, nulas em troca de sinal e extremos limitados. O valor fica entre os nós. Perfis negativos ou desordenados são inválidos. Arquivos antigos usam log por omissão.

q em Pa = ρ em kg/m³ vezes |v inercial − ω × r|² / 2. A coleta adiciona Flight.atmosphere_density, true_air_speed, mach, angle_of_attack e static_air_temperature (kg/m³, m/s, adimensional, graus e K). Confrontar no próximo voo com Flight.dynamic_pressure e speed no referencial solidário ao corpo. Streams independentes podem ter idades diferentes.
