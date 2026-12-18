# Vehicle Intelligence · 0.3.1

## Aquisição, persistência e contexto

O coletor web envia um vínculo ao iniciar, reconectar ou reconstruir o inventário por mudança de estágio. Inspections processa uma consulta por vez em thread separada na conexão existente. Mantém apenas o vínculo pendente mais recente. Não cria streams, não pede recálculo de Δv e não acessa a autoridade manual. O cancelamento entre consultas impede continuar varrendo um vínculo encerrado. Há espera nominal de 1 ms entre leituras. Uma chamada kRPC em andamento pode continuar até retornar. Mudanças de corpo, estágio, veículo ou regressão de UT verificadas entre início e fim invalidam o resultado.

GET /api/inspection retorna status, busy, linked, binding, failure e latest. POST /api/inspection com parâmetros de consulta height, latitude e longitude requer vínculo e X-ASA igual a 1. Ocupado ou sem vínculo retorna 409. O POST solicita somente leituras. Na 0.3.3.1, durante o vínculo, latest contém apenas a leitura pontual da geração corrente em memória. Novo pedido, troca de vínculo ou falha invalidam o resultado apresentado. Sem vínculo, a API pode devolver o último arquivo com linked falso. O navegador oculta o histórico durante a coleta e verifica sessão e estágio. Em pausa anterior à primeira amostra, a sessão vem do vínculo e o estágio da inspeção verificada. A consulta periódica de status no navegador não dispara nova leitura kRPC.

**Isolamento de falhas** · Engine.gimbal_limit e gimbal_locked exigem gimballed verdadeiro. Um motor fixo permanece no inventário com campos inaplicáveis em N/D. Exceções de serviço em propriedades opcionais geram null e registro em issues com peça, estágio ou corpo, chamada, classe e primeira linha filtrada da mensagem. Objetos ausentes mantêm N/D. A inspeção parcial conserva o esquema 1, com issues e context.current_stage aditivos. Cancelamento, perda de transporte e falhas de identificação ou relógio interrompem a consulta. O último erro fatal fica em failure até novo pedido ou vínculo. Perfis anteriores permanecem consultáveis offline. A comparação de inventário parcial exige revisão das lacunas.

telemetry/inspections guarda um JSON por consulta completa com arquivo temporário e substituição atômica para nome único. Esquema 1 contém schema, utc de conclusão, elapsed em segundos, context, catalog, vehicle e changes quando existe versão anterior do veículo. O contexto inclui missão, revisão, nome, UUID, versão ASA, UT inicial e final, altura em m e coordenadas em rad. O cliente kRPC é identificado por metadados do pacote. Versão do jogo e perfil de mods são rótulos opcionais do operador via ASA_GAME_VERSION e ASA_MOD_PROFILE antes de iniciar. Sem esses rótulos ficam nulos. Não há identificação automática confiável do conjunto de mods.

Os campos técnicos possuem value, unit, source e quality. Unidade 1 denota campo adimensional ou categórico. Valores podem ser vetores, listas ou mapas. Campos ausentes ou não finitos usam null. Grupos opcionais ausentes não são prova de inexistência. Use src.intelligence.history(path, name) para ler registros mais recentes primeiro. O comparador agrupa nome interno, estágios, módulos, nome do pai, massa seca e alimentação cruzada por veículo de mesmo nome. Registra adições e remoções, inclusive entre revisões. Não usa IDs kRPC como identidade persistente. Alterações em ajustes isolados ou simetrias de peças idênticas podem escapar. Falhas de leitura podem produzir diferenças aparentes.

## O que é medido

- Vessel fornece situação, tripulação por contagem e capacidade, massa total e seca, posição do centro de massa no corpo rotativo, caixa envolvente no frame do veículo, momento de inércia, torque disponível e velocidade angular. Control fornece estado, SAS, RCS e current_stage. O torque disponível não comprova estabilidade.
- Part expõe ID de objeto, pai, nome, título, módulos, temperaturas interna e externa, máximos, massa, crossfeed e rotação xyzw no veículo. Reconhecimento por propriedades de roda de reação, RCS, superfícies, painéis solares, pernas, rodas e desacopladores, além de módulos de geração, alternadores e outros tipos. Não há orçamento elétrico integrado. Alguns separadores compartilham o tipo de desacoplador.
- Resources.all identifica quantidades nativas do KSP preservadas como contagens. Resource.density em kg/l permite estimar massa pela convenção de volume do jogo. A massa de propelentes soma estoques identificados pelos motores. Acessibilidade, válvulas e consumo de outros sistemas podem reduzir o total utilizável.
- Engine fornece estado, propelentes, proporções, empuxos, Isp atual e no vácuo, limites, combustível, falha, desligamento, reignição e gimbal. Converter gimbal_range de graus a radianos. A classificação é estimada. SolidFuel indica motor fixo típico, independent_throttle implica ajuste próprio e LiquidFuel com Oxidizer indica provável modulação. A descrição instalada de throttle_locked diverge da observação do Swivel. Preservar o sinal bruto e conferir mods. O ensaio não comprovou variação do empuxo com motor ativo.
- Control.current_stage é o contador atual. Part.stage indica ativação e Part.decouple_stage separação, com −1 sem evento. Vessel.stages e decouple_stages agrupam IDs de peças. A primeira lista omite −1, a segunda inclui as peças retidas. Associar IDs dos grupos ao inventário para identificar motores candidatos, paraquedas e desacopladores. Grupo previsto não comprova evento. Não aplicar correção universal de uma unidade nem presumir correspondência por índice da lista.
- ModuleAblator ou recurso Ablator sugerem escudo. Massa, quantidade e rotação da peça são evidências. A normal da superfície protegida continua desconhecida. Parachute fornece estado, condição, armamento, abertura, altitude e pressão mínima convertida de atm em Pa com fator 101325. Presença de peças não garante capacidade de recuperação.

## Indicadores e hipóteses

Em src/physics.py usar SI, r = R + altitude ASL, g = μ/r² e g₀ = 9,80665 m/s². Resultados inválidos ou entradas insuficientes retornam ausência. Fórmulas instantâneas adotam gravidade central e massa positiva.

| Indicador | Cálculo e alcance |
|---|---|
| TWR | F/(mg). Atual pelo empuxo medido, potencial por max_thrust dos ativos, instalado pela soma de Engine.available_thrust. O último supõe operação simultânea, possivelmente impossível. |
| Aceleração propulsiva | F/m em m/s². A gravidade é separada. A aceleração efetiva depende da soma vetorial das forças e do referencial. |
| Pressão dinâmica | ρv²/2 em Pa com densidade local e true_air_speed. |
| Vazão | F/(g₀ Isp) em kg/s, ideal, sem mistura ou perdas adicionais. |
| Δv ideal | g₀ Isp ln(massa inicial/massa final) em m/s. Exige delta_v_ready e dados positivos e coerentes do Stage. Massas previstas após ativação e ao final da queima. Não confundir com massa medida após descarte. Sem perdas aerodinâmicas, de gravidade ou manobra. |
| Energia específica | v²/2 − μ/r em J/kg com velocidade no frame não rotativo do corpo. |

Nenhum desses indicadores simula alcance ou decide uma trajetória.
