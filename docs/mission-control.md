# Web Mission Control 0.3.2

A aba [Pilotagem](pilotagem.md) compartilha o coletor e o instrumento de atitude. O canal de atuação exige autorização independente.

## Fluxo local

O navegador começa em Voo sem iniciar coleta. Com histórico local, exibe o ponto de maior altitude ASL da última série com situação flying como prévia. Na ausência de voo, usa a última série marcada Histórico. Para começar do início, escolha a sessão em Missões, depois use **Reproduzir** ou o cursor. O relógio segue diferenças UTC limitadas a 20 ms–2 s, com 200 ms na ausência de UTC válido. Gráficos de voo mostram até 300 amostras. MET pode permanecer em zero antes da partida. Engenharia sobrepõe duas séries em MET e interrompe curvas em lacunas acima de 0,5 s UT ou valores ausentes. Aceleração temporal também pode produzir esses intervalos.

A lista mantém sessões individuais e oferece agrupamentos do coletor 0.1.0 segundo as regras de [pós-voo](telemetria.md). Confira UUIDs e cronologia antes de interpretar uma série agrupada. Regressões separam séries. O agrupamento é virtual. O seletor de documentos renderiza Markdown com tabelas e mostra relatórios HTML em quadro isolado sem scripts. Links Markdown são resolvidos pelo catálogo local.

Para uma coleta, digite ou selecione missão ASA-NNN e revisão numérica como 01. Para cadastrar uma ficha, informe também nome e descrição completa segundo AGENTS.md. Abra **Nova missão ou revisão de veículo**. O cadastro cria telemetry/ASA-NNN.md ou telemetry/veiculo-NOME-REV.md sem sobrescrever documentos. As fichas locais ficam fora do Git. Não escreve no editor do jogo. O veículo de cada CSV vem do kRPC. Confira a identidade ao conectar. **Conectar e gravar** inicia o monitor. **Encerrar coleta** libera a conexão e atualiza a lista. Encerre entre voos. Fechar as abas não encerra a coleta. Use Parar.bat para encerrar o backend e a coleta local.

## Arquitetura e qualidade

- asa.py mantém assinaturas, transições e gravação. Um observador opcional recebe a amostra após flush. O terminal usa o mesmo núcleo. collector.py controla uma única thread de monitoramento por projeto. O navegador consulta o último estado via WebSocket com atualização nominal a cada 150 ms e tenta reabrir o canal após 1,2 s. Recarregar recompõe o estado atual e até 100 eventos. A curva ao vivo de cada aba recomeça na reconexão de uma página recarregada. A gravação continua no backend, inclusive sem assinantes. As séries históricas ficam em memória. Coleções muito grandes podem encarecer a carga e a renderização.
- analysis.py trata apresentação, qualidade e consulta passiva. SampleObserver define uma entrada de amostras para estudos futuros de PID, sem controlador ou saída de atuação. frontend/attitude.ts e frontend/instruments.tsx projetam a esfera de atitude descrita abaixo. Atitude do astro da 0.1.0 não alimenta o horizonte. Acima de 85° em módulo, roll recebe aviso.
- N/D indica ausência, inválido indica falha de conversão, valor não finito ou fora dos limites verificados. Zero é mostrado numericamente. Desconexão ou mais de dois segundos sem nova amostra ao vivo marcam o conjunto como desatualizado. A partir da 0.2.2, o campo stale identifica sensores com último callback há mais de dois segundos. O diagnóstico histórico também destaca lacunas UTC superiores a dois segundos, separadas dos intervalos de UT.
- Engenharia conta linhas incompletas e inválidas separadamente. Preserva eventos e calcula transições antigas. Além do alerta de massa em solo, sinaliza queda de ElectricCharge de pelo menos 10 unidades em landed entre leituras separadas por até 0,5 s UT. É um filtro de revisão inspirado na ASA-002, sem diagnóstico elétrico.

## API e execução

O inicializador serve apenas 127.0.0.1, confere a porta e aguarda GET /api/health antes de abrir o navegador. A instância registra a porta e uma chave aleatória em .asa-runtime, fora do Git. Não compartilhe essa pasta. Parar.bat envia POST /api/shutdown autenticado e sinaliza o monitor CLI por arquivo. Não usa encerramento por nome de processo. Travas do sistema evitam servidores ou coletores simultâneos na mesma cópia.

| Operação | Recurso |
|---|---|
| GET e POST /api/inspection | consultar ou solicitar [inspeção passiva na Engenharia](vehicle-intelligence.md) |
| GET e POST /api/forecasts | catálogo de resultados e cálculo de [previsão local](trajectory-predictor.md) |
| GET /api/forecasts/{id} | recuperar configuração e resultado congelados |
| GET /api/library | catálogos de missões, documentos e sessões |
| GET /api/flights/{id} | amostras, qualidade e transições |
| GET /api/docs/{id} | Markdown ou HTML da lista permitida |
| GET /api/contracts | consulta pontual independente |
| POST /api/register | missão, revisão, descrição e nome opcional do veículo |
| POST /api/start e /api/stop | iniciar ou encerrar o monitor passivo |
| GET /api/game | presença do processo KSP x64, ou desconhecida |
| POST /api/notes | nova observação local com missão, texto e sessão/MET opcionais |
| GET /api/notes/{mission} | histórico manual da missão, mais recente primeiro |
| GET e POST /api/conditions | consultar e substituir até 100 critérios locais |
| GET /api/parts | inventário da sessão atual com dados recentes |
| WS /api/pilot | estado, caixa-preta e comandos locais autorizados |
| WS /api/live | última amostra, estado de gravação e eventos |

POST exige o cabeçalho X-ASA com valor 1. O servidor verifica host e origem de navegador. Clientes locais confiáveis compartilham o estado, inclusive a ação de encerrar coleta. A aplicação não fornece contas ou acesso remoto.

## Contratos

O painel manual permite adicionar, editar e remover condições. Salve o conjunto para persistir localmente. A última gravação substitui a anterior. Em coleta ao vivo, compare situação, astro, altitude ASL e velocidade de superfície com as faixas inclusivas. Solo inclui pre_launch e landed. Para a peça, todos os termos normalizados precisam aparecer no nome interno e título concatenados. Traduções e nomes semelhantes podem produzir erros. As estimativas não confirmam execução pela sequência de estágios nem conclusão.

Consulta independente, datada e somente por solicitação. Verificação local em krpc.ksp.spacecenter 0.8.0 e KRPC.SpaceCenter.xml instalado. SpaceCenter expõe funds, science, reputation e contract_manager.active_contracts. Cada contrato fornece title, synopsis, notes, parameters e recompensas funds_completion, science_completion e reputation_completion. ContractParameter expõe title, notes, children, completed e failed. O painel percorre os filhos. Não há campos universais de intervalo de altitude, velocidade ou percentual. Os critérios aparecem quando escritos nos títulos ou notas. Sem inferência por telemetria. Dados podem faltar por cena, modo ou servidor. A consulta não recupera retrospectivamente os contratos da ASA-002.

## Atitude na 0.2.2

O referencial de superfície da nave (vessel.surface_reference_frame) tem eixos X para o zênite, Y para o norte e Z para o leste. O referencial do veículo (vessel.reference_frame) tem X à direita, Y à frente e Z para baixo. O coletor lê as direções frente F e direita R transformadas para o referencial local com SpaceCenter.transform_direction. O instrumento não envia comandos. O modo local mostra atitude, sem marcadores orbitais, velocidade relativa ou alvo do navball do jogo.

O instrumento normaliza os vetores, aceita erro de norma inferior a 0,05 e produto escalar absoluto até 0,08. Calcula o topo U pela normalização de F × R e reconstitui R por U × F. Uma direção D é projetada ortograficamente em (D·R, −D·U) no disco quando D·F ≥ 0. A mira permanece fixa. A linha do horizonte segue a projeção do grande círculo de altitude zero. O céu é azul, o solo marrom, o norte vermelho e os paralelos negativos tracejados. A inclinação do horizonte usa atan2(Rx, Ux) e a altura angular usa asin(Fx).

Sem eixos recentes e coerentes, a reconstrução usa pitch p, heading h desde o norte em direção ao leste e roll b convertidos de graus para radianos. F = (sen p, cos p cos h, cos p sen h). Para R₀ = (0, −sen h, cos h), usa R = R₀ cos b − (F × R₀) sen b. A convenção adotada assume roll positivo com a direita descendo. Em voo nivelado, +90° coloca o zênite à esquerda da tela. A direção do roll no jogo ainda requer comparação visual. O rumo orienta os meridianos. Os ângulos numéricos continuam sendo as leituras kRPC.

A 0.1.0 fica sem navball por usar outro referencial. Arquivos como o da ASA-003, sem eixos locais, mostram **Euler · estimado**. Acima de 85° em módulo, rumo e roll podem variar muito. A representação vetorial evita depender desses dois ângulos nos polos. Streams assíncronos podem ainda representar instantes distintos. Sem base confiável nem três ângulos recentes e válidos, o instrumento exibe ausência de atitude.

## Operação e qualidade

| Indicação | Como interpretar |
|---|---|
| Servidor ativo, sem coleta | A página recebe mensagens. A presença de KSP_x64.exe é consultada no Windows a cada 10 s em espera ou desconexão. Falha de consulta produz estado desconhecido. |
| Configurado | Aguardando kRPC, criação de arquivo ou entrada na cena de voo. |
| Sem conexão | Tentativa kRPC falhou. O processo do jogo pode estar aberto sem enlace. |
| Sem veículo ativo | O servidor kRPC respondeu, mas a cena ou o veículo ainda não permite coleta. |
| Aguardando UT | CSV aberto, aguardando primeira linha ou retomada. |
| Gravando | A linha foi escrita e o buffer descarregado. A idade usa relógio monotônico do backend. |
| Pausa no jogo | O indicador paused foi confirmado pelo kRPC. Não há novas linhas durante a pausa detectada. |
| Desatualizado | Mais de dois segundos sem amostra nova. UT sem avanço e fluxo interrompido são possibilidades, sem diagnóstico automático de causa. |
| Erro de atualização | Falha comunicada pelo monitor. O diagnóstico informa tipo e nova tentativa quando aplicável. |
| WebSocket offline | O navegador perdeu a comunicação ou passou três segundos sem mensagem. O estado da gravação é desconhecido para a aba. |

Números normais incluem zero. N/D indica ausência. Inválido marca valor malformado ou fora de faixa. Estimado indica cálculo aproximado, como TWR. Verificar sinaliza ângulos mal condicionados e anomalias de massa. Antigo indica callback atrasado. O congelamento do conjunto recebe aviso e dessaturação do instrumento.

Eventos recentes aparecem primeiro. UT e MET identificam observações da simulação. Horários UTC identificam mudanças operacionais. A decolagem usa pre_launch → flying, e o pouso usa a transição para landed ou splashed. Mudanças de estágio não identificam o acionamento de paraquedas. O registro operacional ao vivo é limitado aos últimos 100 avisos. O histórico exibe eventos do CSV e lacunas calculadas sem inferir pausas retroativas.

## Observações da coordenação

Em Voo ou Missões, digite uma observação e clique em **Salvar observação**. O registro inclui UTC, missão e, se a amostra for da mesma missão, UUID e MET no momento de salvar. A seleção da missão recupera as notas locais em ordem decrescente. Rascunhos ficam na sessão da aba. Os textos salvos ficam em telemetry/observations fora do Git, separados dos CSVs, dos contratos kRPC e do jogo. Recarregue a página para consultar registros salvos por outra aba.

Na 0.3.3, /api/live acrescenta safety ao retrato do coletor. [Painel e checklist](flight-safety.md). O catálogo acrescenta a correspondência histórica ao nome visível e conserva mission bruto.

A 0.3.3.1 separa leituras da sessão e arquivo histórico. Engenharia → Preparação orbital consulta GET /api/readiness/asa-011 para o [estudo offline](orbital-readiness.md) do Explorer III.
