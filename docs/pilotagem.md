# Pilotagem manual no KSP · 0.3.0

O ASA inicia em **MONITORAMENTO**. Abrir a página, conectar o coletor e reproduzir histórico não enviam comandos. A CLI permanece passiva. O jogador mantém acesso aos comandos do jogo.

## Autoridade e diagnóstico · 0.3.4.2

As regras de foco e heartbeat abaixo aplicam-se ao controle manual remoto, inclusive armado. Assistido e automático seguem o [regime de orientação em segundo plano](ascent-guidance.md#orientação-em-segundo-plano--0342). Ativação manual e GO isoladamente não transferem a execução ao controlador. O estado global ATIVO é acompanhado do modo do backend. O aviso em outras seções do Mission Control permite retornar ao painel. Esc na página continua solicitando a devolução.

O canal /api/live alimenta o monitor. O canal /api/pilot mantém sua própria presença e fornece telemetry à conexão titular enquanto a amostra estiver válida. Durante a reconexão do monitor, Pilotagem indica a fonte alternativa. A sessão precisa coincidir com a última sessão monitorada. Essa via não permite armar uma nova aba. Gravação explicitamente inativa, divergência de sessão ou falta de dados alternativos na desconexão solicitam devolução. A interrupção de /api/pilot continua revogando a autoridade. Não há reativação automática.

O estado e a tabela de Pilotagem mostram reason. No diário local, cada devolução inclui release_kind e trigger. Botão, Esc e cancelamento da orientação são voluntary. Ocultação, saída, falha de monitor sem alternativa válida, expiração, desconexão e transições de proteção são automatic. Para trigger igual a backend, reason descreve a decisão do servidor, inclusive corte ou estágio. A aba informa apenas códigos enumerados. Pedidos antigos ou desconhecidos do titular continuam liberando com classificação unknown. A classificação descreve o evento recebido, sem comprovar a intenção humana. Um fechamento abrupto pode chegar ao servidor antes do motivo enviado pela página. Nesse caso vale o encerramento observado. A falha do disco pode impedir a persistência do diário.

## Operação

1. Inicie o ASA local. Em Missões selecione missão e revisão e conecte a gravação. Em Pilotagem compare nome, revisão, sessão, identificador kRPC e MET com o voo esperado. O identificador de objeto vale no vínculo corrente. Confira novamente após qualquer troca.
2. **Armar controle** reserva uma única conexão em **CONTROLE REMOTO ARMADO**. **Ativar controle** habilita envios em **CONTROLE REMOTO ATIVO**. Nenhuma dessas duas etapas move os controles.
3. Os cursores preparam valores. Use Aplicar para enviar. Os cinco atalhos de potência enviam imediatamente. Um eixo aplicado continua solicitado até nova entrada ou liberação. **Neutralizar os três eixos** aplica zero sequencialmente. Cada sistema tem comando independente.
4. Preparar estágio gera uma confirmação individual válida por seis segundos. Confira a transição. Confirmar consome a autorização, verifica novamente estágio e bloqueio e solicita uma única ação. O ASA libera o controle após o envio. Mesmo uma única ação pode ativar várias peças. Diante de resultado incerto confira o jogo antes de qualquer nova ação.
5. **Liberar ao jogador** ou Esc na página devolve a autoridade e indica **CONTROLE LIBERADO AO JOGADOR**. Em manual, a saída de Pilotagem, a perda de foco da janela ou a ocultação da página solicitam liberação. A coleta continua. Em **FALHA** reassuma no jogo. Verifique o motivo e os comandos observados antes de armar novamente.

**Potência e sistemas ficam no último ajuste do simulador.** Não há corte nem restauração automática. A liberação tenta zerar apenas os eixos ainda comandados pelo ASA no objeto original. A contribuição do jogador, trim e SAS pode permanecer. Comunicação interrompida, processo morto ou chamada bloqueada podem atrasar ou impedir o neutro. Não há garantia de tempo real nem possibilidade de desfazer uma chamada já enviada. Nenhuma falha dispara estágio.

## Superfície verificada do kRPC 0.8.0

Inspeção local das definições Python krpc.ksp.spacecenter e documentação instalada KRPC.SpaceCenter.xml. As propriedades abaixo pertencem a Vessel.control. O comandante confirmou seis canais na [ASA-005](../missions/ASA-005.md). Transferência efetiva e estágio seguem pendentes.

| Canal | API | Interpretação |
|---|---|---|
| Potência | throttle, leitura e escrita | 0 a 1, apresentada em %. Persiste após desconexão do cliente. Empuxo, TWR e aceleração vêm da telemetria. |
| Atitude | pitch, yaw, roll, leitura e escrita | −1 a +1, entradas do veículo para foguetes e aeronaves. Sem conversão em ângulos nem alteração de input_mode. |
| Assistência | sas, rcs | Booleanos independentes. SAS é opção manual do jogador. |
| Equipamento | gear, brakes, lights | Booleanos dos grupos do KSP. Não garantem movimento de peças ausentes ou avariadas. |
| Estágio | current_stage, stage_lock, activate_next_stage() | Duas leituras e uma ação. Recusa bloqueio ou número não positivo. A nave ativa pode mudar. |

Os getters de entrada podem combinar teclado, trim e SAS e refletir o ajuste apenas após o próximo passo de física. A caixa-preta distingue envio e leitura posterior. Não se atribui todo o movimento observado ao ASA.

Inventário lido ao vincular e trocar estágio. Engine.throttle é individual. SolidFuel é classificado como fixo. independent_throttle indica ajuste próprio. Apesar do nome, a documentação instalada descreve throttle_locked verdadeiro como afetado pela potência principal. No Swivel inativo o jogo retornou falso. A 0.3.1 usa também o par LiquidFuel e Oxidizer para indicar provável modulação. Essa indicação é provisória, especialmente para peças modificadas. Compare com o motor efetivo no jogo. Uma falha de inventário pode deixar o tipo indisponível.

## Arquitetura e segurança

- O coletor único entrega vínculo e amostras gravadas a Authority. O backend compara cena flight, pausa, ID do veículo ativo e ControlState.full antes de autorizar e escrever. O monitor verifica cena e nave aproximadamente a cada segundo. Pausa detectada, troca, perda da sessão ou encerramento revogam autoridade. Verificação e escrita são chamadas distintas no jogo.
- src/pilot_socket.py recebe exclusivamente WS /api/pilot com subprotocolo asa-pilot-v1, cliente de loopback, Host local e Origin HTTP correspondente à mesma porta. Use a interface compilada pelo servidor local. Não exponha a rede nem use proxy externo. Essas verificações não defendem contra programas maliciosos com acesso à própria máquina.
- src/authority.py serializa decisões. Cada mensagem usa action, seq crescente e ticket do servidor associado à conexão e geração, válido por 900 ms. value contém número ou booleano conforme o canal. stage exige também confirmation. A aba proprietária pode sempre liberar. A troca de geração invalida pedidos anteriores. Nenhum reenvio ou restauração de autoridade após reconexão.
- A aba sinaliza presença a cada 350 ms. O watchdog verifica aproximadamente a cada 150 ms e revoga após 1,6 s sem sinal ou amostra com idade maior que 1,2 s. O tempo é monotônico. O navegador fecha o canal sem resposta por mais de 1,1 s na próxima verificação. Restrições de execução em segundo plano podem antecipar uma liberação.
- src/actuation.py limita canais e valores e concentra as escritas no KspActuator. Controller.propose recebe amostra e alvo e devolve propostas sem acesso ao jogo. Quantity reserva empuxo, aceleração, velocidade, atitude, altitude e direção. Nenhum algoritmo, PID, lançamento autônomo ou execução automática de propostas.
- src/command_log.py mantém o diário [local](telemetria.md). Uma falha de gravação bloqueia novos envios normais. O neutro de proteção ainda é tentado.

## Primeiro ensaio prático proposto

Somente após autorização específica, em ambiente de teste separado da campanha, com jogador presente e veículo parado, motores inativos, potência zero e estágios bloqueados. Não lançar.

1. Confira a identidade, ausência de comandos e estabilidade do CSV. Arme e ative. Confira que outra aba não pode assumir enquanto existir reserva. Ocultar a aba proprietária pode liberar o controle.
2. Se autorizado, teste luzes e restaure o estado inicial. Compare solicitação, resposta visual, leitura posterior e diário. Libere por Esc e verifique que os botões ficam desabilitados.
3. Com autorização para eixos, teste um de cada vez com pequena entrada e neutro imediato. Confira sinais no indicador do jogo. Interrompa diante de qualquer divergência. Teste perda da aba com entradas neutras e confirme que a reconexão exige nova autorização.
4. Encerre a coleta e compare UUID, UT, MET e UTC no CSV e JSONL. Registre versão, veículo, resultado e latência em Observações. Reserve potência com motor ativo, estágio, voo de aeronave e transferência sob carga para ensaios separados e autorizados.

## 0.3.4 · pré-voo e ascensão

O [guia de ascensão](ascent-guidance.md) detalha os bloqueios adicionais. Armar e ativar não bastam para atuar em pré-lançamento. O GO requer verificação do backend e confirmação do comandante em Pilotagem. No Explorer III o bloqueio também cobre os contadores 5 a 2. A orientação inicia em observador e requer nova autorização a cada trecho. Cancelar não corta potência.
