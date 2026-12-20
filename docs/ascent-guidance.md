# Orientação de ascensão · 0.3.4

**Experimental · ASA Explorer III, Rev. 01, Kerbin.** A [ASA-011](../missions/ASA-011.md) permanece NO GO. As [evidências](../entregas/Codex/ascent-guidance-v0.3.4.md) incluem replays e simulação simplificada. A validação no jogo está pendente.

## Da medição ao comando

O coletor grava a amostra e fornece uma cópia lógica dos dados e o contexto passivo de segurança. O leitor secundário obtém capacidade elétrica, comunicação, propulsão e temperaturas por amostragem. A varredura térmica é sequencial e pode perder picos. Guidance em src/guidance.py calcula propostas em memória sem acesso ao jogo. O navegador mostra os resultados em Pilotagem, incluindo até 100 pontos de pitch e potência por UT. A curva observada de potência representa throttle lido, sem comprovar empuxo. Voo exibe o parecer e energia.

A autoridade em src/authority.py mantém o proprietário exclusivo do WebSocket. O ciclo de src/pilot_socket.py verifica o watchdog e aplica no máximo um lote por UT nova, sem fila de trajetórias. Há revalidação antes das escritas. A caixa-preta local telemetry/commands/manual.jsonl relaciona sessão, modo, ajustes, erros em graus, decisão, tentativas, envios e leituras quando disponíveis. CSV e inspeções mantêm o esquema. Histórico e previsão não autorizam atuação.

| Modo de orientação | Autoridade |
|---|---|
| Observador padrão | Calcula sem escrever. A pilotagem manual tem autorização separada. |
| Assistido | Pitch, yaw e roll. Potência e corte são responsabilidade do jogador. |
| Automático | Eixos e throttle, inclusive zero no corte. Somente com empuxo confirmado e durante o estágio autorizado. |

Nenhum modo inicia ignição, avança estágio, circulariza, transmite ciência, executa desórbita, reentrada ou abre paraquedas por conta própria. A separação remota manual mantém preparo e confirmação temporária. O perfil termina na entrega manual.

## Referenciais e regulador

Em [coordenadas locais](architecture/reference-frames.md) vertical, norte e leste, o alvo frontal é (sen p, cos p cos h, cos p sen h). A direita de referência (0, −sen h, cos h) gira pelo roll configurado. A base medida usa frente f, direita r e u = f × r. Vetores fora da tolerância de norma 0,03 ou de ortogonalidade 0,04 invalidam o cálculo. O erro de pitch ou yaw vem de atan2 da projeção do alvo em u ou r e da projeção em f. O roll usa as projeções da direita alvo em −u e r. Isso mantém a referência perto da vertical mesmo com saltos no heading exibido. Não há tentativa de recuperação de atitudes invertidas.

A velocidade angular do referencial fixo do corpo celeste passa para o local via latitude e longitude. Taxas nos eixos são −ω·r, ω·u e −ω·f. Cada saída é saturada em ±1 e usa ganho × (1,4 e + 0,06 ∫e dt − 0,85 taxa), em radianos e segundos UT. A integral fica em ±0,6 rad·s e só acumula sem saturação ou quando o erro ajuda a dessaturar. O ganho é a raiz da razão de massa limitada a 0,5–1,2, com referência de 15.470 kg no Reliant fixo e 7.400 kg no Swivel com gimbal. Este último recebe fator adicional 0,65. É uma aproximação da autoridade, sem identificação de inércia ou torque. Troca de estágio e ΔUT fora de (0, 0,65] reiniciam PID e derivada de apoastro. A descontinuidade também bloqueia o ciclo.

## Perfil inicial e limites

Os parâmetros ajustáveis em Pilotagem têm limites em LIMITS. A alteração requer controle ativo em solo no modo observador e invalida o GO. Referência inicial de 100.000 m ASL, heading 90° e roll 90° para a orientação do Explorer III.

1. PRELAUNCH e VERTICAL mantêm referência de 90°. KICK interpola com a velocidade de 60 a 145 m/s até o ângulo da trajetória de superfície atan2(Vvertical, Vhorizontal) menos 7°. TURN acompanha essa curva com inclinação máxima de 87° desde a vertical.
2. TRANSITION indica ausência de empuxo inferior ou contador 3. SECOND usa contador 2 e pede ângulo de trajetória menos 5° e menos até 25° adicionais pelo quadrado da fração de apoastro atingida, limitado a 0–65°. A fase por si só não prova ignição. A variação de pitch fica em 2,5°/s ou 1,4°/s acima de 70% do q limite.
3. TWR disponível usa empuxo disponível dividido pelo peso local com g = μ/(R+h)². A potência toma o menor entre 100%, 2,5/TWR, 30.000 Pa/q e o fator 1 − erro angular/40° limitado a 25–100%. O limite de q é alvo de modulação e pode ser excedido.
4. A projeção soma ao apoastro 0,6 s de crescimento instantâneo positivo. APPROACH reduz potência nos últimos 18 km pela fração restante, com fator mínimo de 8%. CUTOFF fica retido ao faltar até 250 m projetados ou ao atingir reserva mais 20 m/s. HANDOFF indica fim do empuxo após corte ou contador inferior a 2. Uma proposta em observação pode permanecer retida mesmo se o jogador seguir outro perfil.
5. Δv ideal usa a equação do foguete com 5 kg por unidade de mistura limitada por LF/0,45 e Ox/0,55. Até 4.000 kg pertencem ao superior, o excedente ao inferior, com descarte nominal de 2.080 kg e Isp de vácuo 310/320 s. A reserva inicial de 200 m/s exclui custo de circularização e perdas. O saldo requer nova avaliação para qualquer manobra.

## Energia e bloqueios

Capacidade por resources.max, com hipótese de 50 EC somente para o perfil conhecido se indisponível. Acima de 50% normal, de 25% a 50% atenção, de 10% até abaixo de 25% recomendação de suspender transmissões e abaixo de 10% crítico. Limiares ordenados configuráveis. A diferença de carga em até oito segundos UT estima consumo líquido incluindo geração. Autonomia = carga/consumo com intervalo mínimo de um segundo e consumo acima de 0,001 EC/s. Sem drenagem mensurável fica indeterminada. Uma transmissão em rajada pode esgotar a bateria antes da reação.

O parecer de Voo sozinho não libera comandos. Armamento e ativação precedem o GO do comandante em Pilotagem com quatro confirmações e verificações automáticas normais. Para o Explorer III exige contador 5, massa de 15.000 a 15.500 kg, energia conhecida não crítica e orçamento válido. A aprovação fica ligada a sessão, missão, veículo, revisão e corpo. NO GO bloqueia a atuação remota em pré-lançamento e nos contadores 5 a 2 do Explorer III. O teclado do jogo permanece independente.

Nos modos por trecho da 0.3.4, cada trecho propulsivo requer autorização específica após verificação de motor, estágio, empuxo, SAS desligado, comunicação, controle completo e telemetria recente. A troca encerra a orientação. Não há retomada automática. Falta de dados essenciais, pausa, energia crítica, alarme térmico, falha de diário ou vínculo, descida, q acima de 1,7 vezes o limite, erro acima de 30°, roll acima de 45° ou rotação acima de 0,7 rad/s impedem atuação guiada. Idade máxima guiada de 0,55 s, watchdog de 1,6 s. Cancelamento sinaliza interrupção e tenta zerar só os eixos usados. Potência e sistemas permanecem como estavam. Uma RPC em curso pode atrasar a liberação ou impedir confirmação. Perder controle com potência alta exige atenção especial.

## Ensaios pendentes sob o [protocolo ASA](operations/standard-operating-procedures.md)

**ASA-011-OBS-01 · KSP → navegador → KSP.** Pré-condições de cena de voo já aberta na plataforma, comandante presente, coleta passiva autorizada e sem atuação. 1. Conferir foco, veículo, revisão, estágio, EC e empuxo no KSP. 2. Mudar ao navegador e comparar a mesma sessão em Voo e Pilotagem, observador, gráficos, NO GO e leituras de energia. 3. Voltar ao KSP e conferir estado inalterado. Esperado e parada em concordância sem comandos. Em divergência manter controle local, registrar UT e interromper o ensaio.

**ASA-011-CTRL-02 · futuro ensaio isolado no KSP → navegador → KSP.** Pré-condições ainda não atendidas. Exige ambiente descartável separado da campanha, validação passiva, autorização específica do comandante, planos aprovados, GO técnico e humano registrado no solo e trecho propulsivo previamente estabelecido por procedimento independente. 1. No KSP confirmar foco, estágio, empuxo, SAS desligado, energia, margem e prontidão para retomada. 2. Mudar ao navegador, conferir identidade e frescor, armar e ativar, autorizar apenas o modo e trecho aprovados. Comparar sinais, amortecimento, erros e resposta, começando pelo assistido. 3. Cancelar e devolver controle. 4. Voltar ao KSP e confirmar autoridade manual, eixos e potência. Parar na confirmação ou antes de qualquer transição de estágio. Em divergência cancelar imediatamente, priorizar controle local e aplicar ASA-PAUSA-01 se necessário. Um ensaio automático posterior requer nova autorização e comparação independente entre corte, empuxo observado, apoastro e margem. Nenhum lançamento está autorizado por este documento.

## Orientação em segundo plano · 0.3.4.2

O [relatório](../entregas/Codex/background-guidance-v0.3.4.2.md) descreve a validação simulada. A conexão de Pilotagem conserva a exclusividade e o direito de cancelar. A autorização do trecho exige GO válido e confirmação do backend em voo propulsivo. Antes dessa confirmação valem as regras manuais. Um trecho não atravessa mudança de estágio.

| Evento | Manual remoto armado ou ativo | Assistido ou automático confirmado |
|---|---|---|
| Perda de foco, outra aba, minimização, outra seção do painel | Solicita devolução | Prossegue sob supervisão do backend |
| Temporizadores JavaScript suspensos | Expira sem heartbeat | Independente de temporizadores JavaScript |
| Queda isolada de /api/live | Requer amostra alternativa válida da mesma sessão | A autoridade verifica a fonte diretamente |
| Fechamento da página, recarga, perda de /api/pilot ou descarte da aba | Devolve ao detectar | Devolve ao detectar |
| Pausa observada, perda kRPC ou amostras vencidas | Revoga | Revoga |
| SAS ligado | Não é comando de devolução manual | Encerra o trecho e bloqueia nova orientação enquanto ligado |

**ASA-011-BG-01 · cancelamento local em futuro ensaio autorizado · KSP.** Pré-condições de ensaio ainda pendentes. Veículo e fase conferidos, ambiente isolado, foco no KSP, tripulação protegida, SAS disponível e previamente testado, desligado e com energia e controle suficientes. Trecho guiado já autorizado e confirmado. Este bloco não autoriza lançamento.

1. No KSP, acionar o SAS pelo controle configurado e confirmar o indicador ligado. Manter ligado para permitir leitura. Não alternar repetidamente.
2. Conferir a resposta local dos eixos e a potência. O ASA tenta neutralizar somente os eixos utilizados. O SAS pode continuar atuando. A potência não é cortada pela devolução.
3. Parar com controle local confirmado. Se o SAS não engatar, a resposta for incerta ou houver risco, aplicar imediatamente [ASA-PAUSA-01](operations/standard-operating-procedures.md) ainda no KSP. Manter a pausa até esclarecer o estado.

Resultado esperado no backend quando o SAS é observado durante o trecho é FALHA com motivo de cancelamento e retirada da autoridade. A confirmação visual do SAS por si só não prova que a RPC foi processada. Após estabilização, a transição KSP → navegador permite auditar a linha de liberação. Uma nova autorização é obrigatória para qualquer retomada remota. Nenhum atalho global, comando de estágio ou alteração dos grupos de ação foi instalado.

## Lançamento automatizado

A partir de 0.3.5, o lançamento completo tem uma autorização própria. O modo por trecho continua encerrando no estágio. A nova sequência só admite ASA-011, Explorer III Rev. 01 em Kerbin, alvo de 100.000 m ASL e rumo 90°. O parecer técnico é recalculado a cada amostra. O clique confirma a decisão humana e a existência de plano de recuperação. O software não verifica a aprovação documental. Uma leitura GO não constitui autorização operacional da campanha.

**ASA-011-AUTO-01 · procedimento futuro em ambiente isolado, sem autorização de execução nesta entrega.** Pré-condições pendentes de aprovação do comandante, plano de recuperação, ensaio local do SAS, pilha e ordem conferidas, plataforma estável, potência zero e controle de contingência disponível.

1. KSP → navegador. Conferir foco, gravação, sessão, veículo e perfil em Pilotagem. Parar se houver divergência ou bloqueio. Não armar o modo manual.
2. Somente após autorização explícita de ignição e separação, um clique em **Executar lançamento** autoriza os três eventos da ascensão. A ignição pode ocorrer no próximo ciclo. Não repetir em caso de dúvida.
3. Após confirmação do backend, navegador → KSP. Acompanhar o voo com a página aberta. Resultado esperado é corte com potência e empuxo observados em zero. Parar a sequência no corte e verificar o apoastro real. Não há inserção orbital.
4. Em divergência, aplicar ASA-011-BG-01 no KSP e ASA-PAUSA-01 se necessário. No navegador permanecem Esc e Cancelar. A devolução de emergência preserva a potência e tenta neutralizar os eixos. Não confundir cancelamento com corte. Perda do canal de Pilotagem, pausa ou falha de telemetria não permitem retomada automática.
