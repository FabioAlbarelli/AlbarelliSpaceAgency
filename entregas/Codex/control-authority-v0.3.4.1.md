# ASA Flight Control v0.3.4.1 · Control Authority

20/12/2026 · [ASA-011](../../missions/ASA-011.md) · [Explorer III Rev. 01](../../vehicles/ASA-Explorer-III-01.md) · plataforma, NO GO para voo.

## O que os registros permitem concluir

Sessão e88152207fbb40ba81b09b244fc95cf7 da 0.3.4. O CSV local, inicialmente exibido com tamanho zero, ficou disponível com 4.394 linhas entre 10:38:11.914 e 11:08:27.068 UTC. SHA-256 reconferido após a regressão.

`6794199c79843b72bdae0273e18f0e6b35e780107260e608cc4702909c17e6e3`

| Ativar UTC | Liberar UTC | Duração | Maior intervalo CSV | Última linha antes da liberação |
|---|---|---:|---:|---:|
| 11:00:35.861 | 11:01:00.011 | 24,150 s | 415 ms | 131 ms antes |
| 11:01:35.469 | 11:01:46.160 | 10,691 s | 400 ms | 292 ms antes |
| 11:03:35.814 | 11:04:30.895 | 55,081 s | 416 ms | 27 ms antes |

Cálculo pelas diferenças UTC entre linhas consecutivas na janela de cada par com 300 ms adicionais de cada lado. MET e potência registrados em zero, estágio 5, pre_launch, UT avançando e missing vazio. stale inclui valores constantes sem callback recente. A cadência das amostras não mede o atraso até a tela. GO automático relatado pelo comandante. O diário contém nove eventos da mesma conexão, três sequências de armar, ativar e liberar. Sem aprovação humana registrada, escrita ou orientação autorizada.

**Causa comprovada no código e reproduzida em bancada.** A mensagem antiga só era emitida em Authority.command ao receber release do titular. Em usePilot, a queda do WebSocket passivo tornava online falso e disparava a mesma solicitação que o botão. Na 0.3.4, interromper somente /api/live com o Edge em primeiro plano e /api/pilot operacional reproduziu a mensagem na primeira queda, após 32 amostras simuladas. O defeito era condicionar a permanência da autoridade à conexão de exibição mesmo com a fonte atualizada.

**Limite da investigação histórica.** Os três pedidos vieram da aba titular. A origem constante afasta a recriação do canal de Pilotagem entre eles. Falhas do watchdog, expiração de telemetria e encerramento do canal teriam produzido FALHA. A versão antiga não diferenciava Esc, botão, cancelamento, ocultação, pagehide, desmontagem e perda do monitor. Não havia gatilho por blur isolado. Sem rastreamento sincronizado de visibilidade, teclado e /api/live, é impossível atribuir a cada horário o evento exato ou provar queda da rede. Não há evidência de interferência do PID.

## Correção e limites

O [protocolo](../../docs/pilotagem.md) usa a mesma amostra do backend no canal do titular durante a reconexão do monitor, com mesma sessão e idade válida. A cópia para a interface ocorre em view, sem consulta kRPC adicional no coletor. Nenhuma mudança no CSV, PID, referências, controle de estágio ou GO. O diário e a interface diferenciam devoluções voluntárias e automáticas. O backend classifica o código recebido e mantém o motivo de suas próprias decisões. Clientes antigos não identificados recebem classificação indeterminada.

Heartbeat a cada 350 ms, ticket de 900 ms, fechamento pelo navegador acima de 1,1 s sem resposta, watchdog de 1,6 s verificado aproximadamente a cada 150 ms, amostra de até 1,2 s e limite guiado de 550 ms. A serialização das decisões usa RLock. Chamadas de controle e diário síncrono sob esse bloqueio podem atrasar a resposta, mesmo com o transporte delegando trabalho a threads. Não há medição histórica da fila ou da latência RPC. Não se ampliou nenhuma tolerância.

## Validação offline

- 101 testes Python, compileall, pip check e build TypeScript/Vite aprovados. Casos de titular exclusivo, dados vencidos, watchdog, desconexão, falha de diário, neutralização, GO, modos e motivos de devolução.
- 16 testes Playwright em Edge aprovados em 21 s. Primeira rodada sem o histórico da ASA-003 pulou um caso. Ao incluí-lo, uma tabela de Missões ampliou a página de 390 para 609 px. O painel agora ocupa a largura disponível no celular, preservando a rolagem interna. Nova rodada completa sem omissões. Avisos do Node e uma desconexão de transporte durante a primeira rodada. Edge executado fora da sandbox após falha de inicialização restrita.
- [Bancada de permanência](../../tools/authority_soak.py) executada com python -m tools.authority_soak após o build. Edge headless, WebSockets locais, relógio real, autoridade e watchdog de produção, adaptador simulado, amostras sintéticas na plataforma e diário temporário. Interrupção do monitor a cada 30 s após a primeira queda. A bancada verifica estado ativo, sequência do diário e ausência de escritas.

**Permanência aprovada.** Controle ativo por 301,459 s após GO simulado, 1.485 amostras em 303,852 s de bancada, dez quedas do monitor, zero escritas no adaptador. Uma única devolução, voluntária pela tecla Esc ao final. O ajuste posterior de CSS atingiu apenas Missões em telas pequenas e passou pela suíte completa do Edge.

Sem acesso de controle ao KSP. Validação em jogo pendente. Telemetria bruta, diário e binários excluídos da publicação.
