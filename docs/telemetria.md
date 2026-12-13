# Telemetria 0.1.0

CSV UTF-8 com vírgulas, ponto decimal e cabeçalho. Cada linha repete session (UUID), mission, version, vessel (nome inicial), body (astro) e utc (instante de coleta ISO 8601 UTC). Célula vazia indica ausência. Vetores e mapas usam JSON, com null para valores perdidos.

| Colunas | Unidade e referência |
|---|---|
| ut, met | segundos universais do KSP e segundos de missão |
| mean_altitude, surface_altitude, bedrock_altitude | m do centro de massa sobre nível médio, superfície mais próxima incluindo mar, e terreno incluindo fundo oceânico |
| latitude, longitude | graus geográficos do astro |
| vertical_speed, horizontal_speed, speed | m/s vertical com subida positiva, horizontal e módulo relativo à superfície |
| acceleration | vetor XYZ em m/s², derivada da velocidade, inclui gravidade |
| pitch, heading, roll | graus de arfagem sobre horizonte, rumo desde o norte e rolagem longitudinal |
| angular_velocity | vetor XYZ em rad/s pela regra da mão direita |
| static_pressure, dynamic_pressure | Pa estáticos e dinâmicos, com possível contribuição da água na pressão estática |
| mass, thrust, available_thrust | kg totais, N atuais e N disponíveis |
| twr | empuxo atual × (raio equatorial + altitude média)² / (massa × parâmetro gravitacional), adimensional, aproximação esférica |
| resources | quantidade total por nome de recurso em unidades KSP, incluindo combustíveis e oxidantes |
| engine_throttle | ajuste efetivo de cada motor de 0 a 1 por índice local iniciado em 1, indicador de potência solicitada sem conversão para watts |
| current_stage, situation | número do estágio no painel e estado kRPC |
| apoapsis_altitude, periapsis_altitude | m acima do nível de referência do astro |

Referencial body.reference_frame centrado no astro e solidário à rotação. X aponta para o equador a 0°, Y para o polo norte e Z para o equador a 90° E. Atitude relativa ao horizonte local. Rumo e rolagem perdem precisão na vertical.

Streams e coleta nominal a 5 Hz de relógio real. Cada linha usa os últimos valores recebidos, sem sincronização atômica. UT repetido é descartado. Pausa, cena, veículo e astro são verificados a cada segundo, com possível atraso nessa janela. Aceleração temporal altera o intervalo de UT. O CSV pode ficar apenas com cabeçalho em pausa.

Mudança detectada de estágio, astro, veículo, retorno de UT ou reconexão abre outra sessão. Há lacunas durante o recadastro. Índices de motores podem mudar. Alterações de configuração sem esses eventos exigem reiniciar o monitor para atualizar o inventário. Falha de stream opcional pode deixar campos ausentes até nova sessão.
