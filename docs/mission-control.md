# Mission Control 0.2.0

## Fluxo local

A janela começa em Missões sem abrir conexão. Escolha a sessão e use **Abrir no painel**, depois **Reproduzir** ou o cursor. O relógio segue diferenças UTC limitadas a 20 ms–2 s, com 200 ms na ausência de UTC válido. Gráficos de voo mostram até 300 amostras. MET pode permanecer em zero antes da partida. Engenharia sobrepõe duas séries em MET e interrompe curvas em lacunas acima de 0,5 s UT ou valores ausentes. Aceleração temporal também pode produzir esses intervalos.

A lista mantém sessões individuais e oferece agrupamentos do coletor 0.1.0 segundo as regras de [pós-voo](telemetria.md). Confira UUIDs e cronologia antes de interpretar uma série agrupada. Regressões separam séries. O agrupamento é virtual. Fichas Markdown e relatórios HTML locais abrem pelo aplicativo associado. Só abra HTML de procedência conhecida.

Para uma coleta, digite ou selecione missão ASA-NNN e revisão 01 ou Rev. 01. Para cadastrar uma ficha, informe também nome e descrição completa segundo AGENTS.md. O cadastro cria exclusivamente telemetry/veiculo-NOME-REV.md. Não escreve no editor do jogo. O veículo de cada CSV vem do kRPC. Confira a identidade ao conectar. **Conectar e gravar** inicia o monitor. **Encerrar coleta** libera a conexão e atualiza a lista. Encerre entre voos. A janela aguarda o retorno do coletor ao fechar.

## Arquitetura e qualidade

- asa.py mantém assinaturas, transições e gravação. Um observador opcional recebe a amostra após flush. O terminal usa o mesmo núcleo. mission_control.py consome uma fila no Qt a cada 80 ms. Monitor, catálogo e consulta pontual de contratos usam threads fora da janela. As séries históricas ficam em memória. Coleções muito grandes podem encarecer a carga e a renderização.
- analysis.py trata apresentação, qualidade e consulta passiva. SampleObserver define uma entrada de amostras para estudos futuros de PID, sem controlador ou saída de atuação. instruments.py desenha curvas e horizonte local com rotação oposta ao roll e deslocamento pelo pitch. Atitude do astro da 0.1.0 não alimenta o horizonte. Acima de 85° em módulo, roll recebe aviso.
- N/D indica ausência, inválido indica falha de conversão, valor não finito ou fora dos limites verificados. Zero é mostrado numericamente. Desconexão ou mais de dois segundos sem nova amostra ao vivo marcam o conjunto como desatualizado. Não há relógio independente para cada sensor. O CSV não permite medir a idade de cada stream.
- Engenharia conta linhas incompletas e inválidas separadamente. Preserva eventos e calcula transições antigas. Além do alerta de massa em solo, sinaliza queda de ElectricCharge de pelo menos 10 unidades em landed entre leituras separadas por até 0,5 s UT. É um filtro de revisão inspirado na ASA-002, sem diagnóstico elétrico.

## Contratos

Consulta independente, datada e somente por solicitação. Verificação local em krpc.ksp.spacecenter 0.8.0 e KRPC.SpaceCenter.xml instalado. SpaceCenter expõe funds, science, reputation e contract_manager.active_contracts. Cada contrato fornece title, synopsis, notes, parameters e recompensas funds_completion, science_completion e reputation_completion. ContractParameter expõe title, notes, children, completed e failed. O painel percorre os filhos. Não há campos universais de intervalo de altitude, velocidade ou percentual. Os critérios aparecem quando escritos nos títulos ou notas. Sem inferência por telemetria. Dados podem faltar por cena, modo ou servidor. A consulta não recupera retrospectivamente os contratos da ASA-002.
