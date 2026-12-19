# Procedimentos operacionais ASA

Aplica-se ao jogador, à coordenação e futuramente ao Mission Executive e ao Safety Supervisor. Cada bloco deve caber na fase atual. Em operações críticas transmita apenas o próximo bloco e aguarde confirmação.

| Campo obrigatório | Regra |
|---|---|
| ID | Missão, fase e número inequívocos |
| Ambiente | KSP, navegador, terminal ou editor. Nomear o destino de toda transição e conferir o foco. |
| Pré-condições | Identificar veículo, cena, fase, estado observado e responsável. Revalidar imediatamente antes de ações irreversíveis e obter confirmação explícita. |
| Sequência | Numerar em ordem de execução. Terminar verificações no ambiente atual antes da troca. |
| Resultado esperado | Descrever um sinal verificável. Estimativas e intenção não provam execução. |
| Parada | Esperar confirmação do operador ou da fonte indicada. Registrar separadamente intenção, comando enviado, estado observado e resultado confirmado. |
| Contingência | Em divergência interromper o experimento, preservar autoridade manual e priorizar a tripulação sobre medições e contratos. |

**ASA-PAUSA-01** · KSP em voo, foco e atalhos verificados. 1. Usar o comando de pausa configurado (Esc no padrão). 2. Conferir o menu e a suspensão do tempo do jogo. Esperado e parada em pausa confirmada. Se o estado for incerto, não repetir comandos de estágio. Espaço no padrão avança o estágio e pode iniciar ignição ou separação. Recuperar veículo é uma ação distinta da pausa e de encerrar o CSV.

## Requisitos futuros

Antes de enviar comandos próprios, conferir plano autorizado, fase, próximo estágio e peças afetadas, pré-condições de separação, motor, propelente, altitude, velocidade, q, limites térmicos, paraquedas, trajetória recuperável e integridade e idade das comunicações. Bloquear na camada ASA solicitações incompatíveis ou sem evidência suficiente. Registrar a decisão e conferir o efeito antes de avançar. Não supor interceptação do teclado físico. A autoridade manual permanece com o comandante. Nenhum supervisor ou bloqueio foi instalado nesta versão.

## Parecer de segurança da 0.3.3

Toda nave ou avião requer nome e descrição. Nenhum lançamento autorizado sem plano de recuperação. Sobrevivência da tripulação precede ciência, metas e contratos. Identificar ambiente e foco em cada instrução. Separar planejamento, autorização, execução e confirmação. Uma intenção ou um envio não comprova efeito. Registrar exceções, acidentes e decisões mesmo após reversão. Incorporar as lições ao projeto e à missão seguintes. O checklist consultivo não concede autoridade, não bloqueia entradas manuais e não substitui confirmação do comandante.

## 0.3.4 · autorização de ascensão

O parecer consultivo e a aprovação remota são distintos. O backend exige GO e autorização explícita por trecho guiado. A orientação não inicia queimas ou separações. O cancelamento tenta neutralizar eixos e conserva potência. Os [blocos ASA-011-OBS-01 e ASA-011-CTRL-02](../ascent-guidance.md) separam observação e ensaio futuro controlado. ASA-011 permanece NO GO.
