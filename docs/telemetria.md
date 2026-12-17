# Telemetria 0.1.1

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

Na 0.1.1, somente pitch, heading e roll vêm de vessel.flight(vessel.surface_reference_frame), com eixos para cima, norte e leste. Na 0.1.0 todos usavam body.reference_frame. Não comparar diretamente atitudes das duas versões.

revision é o rótulo opcional da revisão. missing lista chaves ausentes separadas por |, inclusive resource_Nome e engine_N. Na inicialização o monitor espera até 1 s pela primeira atualização completa após cadastrar streams. Depois conserva ausências, inclusive null nos mapas, sem interpolar. Um stream opcional encerrado pode permanecer indisponível. O terminal arredonda grandezas contínuas a duas casas e exibe N/D para ausências. O CSV mantém a precisão recebida.

events registra mudanças de situação e estágio, ignição e corte por passagem de empuxo entre zero e positivo, inversão de velocidade vertical de positiva para não positiva em flying após superar 5 m/s, salto de massa acima de 5% em pre_launch sem empuxo e retomada de conexão. Eventos usam a última leitura válida de cada campo. São instantes de observação, sujeitos a atrasos e lacunas.

A troca de estágio mantém os streams principais e renova motores e recursos. Índices podem mudar. Outras mudanças de inventário exigem reinício. A reconexão no mesmo processo reutiliza o UUID para mesma missão, nome de veículo, revisão e astro sem regressão de UT ou MET. Mudança observada de cena, veículo ou astro, retrocesso temporal ou reinício separam sessões. Veículos homônimos durante uma desconexão podem ser confundidos. Não há recuperação de amostras durante a interrupção.

O pós-voo ordena segmentos pelo UTC inicial, separa regressões de MET, UT não crescente, mudança de identidade e retorno de landed a pre_launch. Informe voos distintos em grupos separados. Cada gráfico usa MET, mínimo, máximo e contagem dos pares válidos, incluindo solo. As curvas são interrompidas em ausências ou intervalos acima de 0,5 s UT. O pós-voo recalcula transições físicas, sem inferir reconexões.

Na 0.2.0, throttle é a leitura da potência comandada global de Control.throttle entre 0 e 1, apresentada em porcentagem. Não existe nos CSVs anteriores. engine_throttle continua separado. O painel usa o módulo do vetor acceleration em m/s². Consulte o [guia de qualidade](mission-control.md).

## Extensão 0.2.2

Novos campos após engine_throttle, sem reescrever o histórico. forward_local e right_local são vetores JSON unitários XYZ da frente e direita da nave no referencial zênite, norte, leste. parachutes contém estados kRPC em JSON por índice do inventário corrente, como stowed, armed, semi_deployed, deployed e cut. Armado não implica aberto. A primeira observação de abertura parcial ou completa é marcada e pode ocorrer após o instante físico. Recadastro pode mudar índices ou repetir uma observação.

stale, após missing, lista chaves de sensores com valor disponível e mais de dois segundos desde o último callback. TWR herda atraso de massa, empuxo ou altitude. Valores antigos permanecem no CSV para auditoria. A idade mede o recebimento do callback, sem garantir atualização interna do jogo. Os CSVs anteriores não fornecem esse dado. Consulte [projeção e limitações](mission-control.md).

## Extensão 0.3.0

Novos CSVs acrescentam control_inputs, objeto JSON com pitch, yaw, roll, sas, rcs, gear, brakes e lights observados. Os ângulos da nave continuam em colunas distintas. throttle e engine_throttle permanecem nos campos existentes. Os arquivos antigos continuam legíveis sem migração.

telemetry/commands/manual.jsonl recebe um evento por linha. Cruze session e vessel_id com a sessão e o vínculo kRPC. mission, vessel, revision, version, ut e met vêm da última amostra disponível e podem faltar antes do vínculo. utc data o evento. origin identifica a conexão ou a proteção. command, requested, observed, result e reason descrevem pedido e resultado. O mesmo id correlaciona tentativa, envio e leitura. A interface mostra os últimos 25 registros do processo.

A leitura direta ocorre em nova amostra após pelo menos 250 ms. Troca de vínculo, substituição ou liberação pode encerrar a observação sem confirmação, especialmente em estágio. A tentativa de neutro de proteção registra o retorno da chamada sem esperar leitura. Um campo nulo significa leitura ausente. Um envio incerto nunca é repetido automaticamente. Veja [Pilotagem](pilotagem.md).

## Extensão 0.3.1

O CSV conserva as colunas da 0.3.0. stale identifica tempo sem novo callback por campo. Um valor constante também pode ficar sem callback. A interface separa esse aviso da falta de novas linhas. O evento de diagnóstico agora explicita o intervalo de dois segundos do callback. Consulte [ASA-005](../missions/ASA-005.md) para as medições e [inspeções](vehicle-intelligence.md) para o esquema independente de Engenharia.

Na 0.3.3 a coluna stale permanece para auditoria. A ausência de callback individual deixou de gerar eventos repetitivos. Regressão de UT ou MET encerra o segmento e sinaliza possível reversão. A próxima gravação recebe novo UUID. Ver [qualidade e estados](flight-safety.md).
