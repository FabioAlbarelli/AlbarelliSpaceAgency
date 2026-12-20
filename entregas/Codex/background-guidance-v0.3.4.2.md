# ASA Flight Control v0.3.4.2 · Background Guidance

20/12/2026 · [ASA-011](../../missions/ASA-011.md) · [Explorer III Rev. 01](../../vehicles/ASA-Explorer-III-01.md). Missão aberta, NO GO. Nenhum comando no KSP, nenhuma mudança na campanha.

## Investigação da v0.3.4.1

O comandante relatou a mudança de foco. Na sessão 68f516c2037746c98994897098fd3043 a caixa-preta registra arm às 11:25:22.873, activate às 11:25:23.482 e release automático às 11:25:57.190 UTC com trigger hidden. Foram 33,708 s de controle manual ativo. Ocultação foi o evento observado pela página. A perda de foco isolada não era tratada pela versão anterior. Não há autorização de trecho guiado nesse intervalo.

A sessão continuava em gravação. A primeira tentativa de leitura integral encontrou o arquivo em uso. O hash abaixo cobre o cabeçalho e 9.468 amostras (13.819.810 bytes). A leitura seguinte já tinha uma amostra adicional. As 137 entre ativação e liberação indicavam pre_launch, estágio 5, MET e potência zero. O mesmo prefixo foi reconferido com SHA-256 idêntico enquanto o arquivo crescia. O CSV permanece fora do Git.

`698484548f7243f57ed828be0ced1999e623be0802b8e47a20361d2820ecfda1`

## Decisão de projeto

O PID já calculava no backend. A aba enviava release por ocultação e mantinha o mesmo prazo manual em todos os modos. Suprimir apenas o evento de visibilidade deixaria o controlador dependente de temporizadores suspensos pelo navegador.

- O titular exclusivo continua vinculado ao WebSocket local. Armar e ativar permanecem manuais. Perder foco, ocultar ou sair de Pilotagem solicita a devolução manual. O heartbeat manual continua a cada 350 ms com watchdog de 1,6 s.
- A autorização de trecho troca a geração dos tickets. O backend assume os eixos no assistido e também a potência no automático. Somente um lote concluído sobre nova UT renova a autoridade guiada de 1,6 s. O limite de amostra guiada continua em 550 ms. A página conserva cancelamento e o ajuste manual de potência no assistido. Nenhuma retomada automática.
- A interface distingue os modos e preserva o canal em outras seções. Esc na página e o botão de cancelamento continuam disponíveis. Ocultar difere de fechar, recarregar ou descartar a aba. A [matriz operacional](../../docs/ascent-guidance.md#orientação-em-segundo-plano--0342) explicita os casos de perda, pausa e contingência.
- No iniciador, o protocolo websockets do Uvicorn permite ping nativo a cada 300 ms com prazo de resposta de 900 ms. O protocolo sansio instalado não programava esses pings. O teste sem pong revelou 11,377 s até a devolução pela espera adicional de encerramento. SupervisedSocket limita a espera de fechamento a 50 ms. Quatro medições com a fonte atualizada registraram 0,994 s, 0,993 s, 0,996 s e 0,998 s até revogar. É uma medição local, sem garantia de tempo real. Mudanças nas versões fixadas de Uvicorn ou websockets exigem nova validação.
- A ligação do SAS no KSP é o sinal local de cancelamento. SAS desligado já era obrigatório na entrada. O backend considera tanto a amostra quanto a leitura direta antes das escritas. A proteção revoga e tenta neutralizar os eixos usados, preservando potência e sistemas. SAS indisponível, falta de energia, uma RPC bloqueada ou uma transição breve demais podem impedir ou atrasar a detecção. A pausa observada também revoga. Não se infere intenção humana de um estado de SAS.
- O diário registra arm, activate, mode, guide e release com sessão e origem. A devolução identifica o regime anterior e a causa. A revogação por pausa ou SAS dentro de uma escrita já encerra o vínculo e não deve produzir outra devolução no tratamento da exceção.

## Evidências de bancada

- 106 testes Python aprovados, incluindo 300,2 s por modo em relógio controlado, bloqueio de renovação guiada por heartbeat, exclusividade, pausa durante escrita, perda kRPC, leitura vencida, mudança de estágio, SAS e retomada explícita. compileall e pip check aprovados.
- Build TypeScript e Vite aprovado após corrigir o nome da função de navegação. 16 testes Playwright em Edge aprovados no transporte final, com visibilidade, perda de foco manual, navegação interna guiada e cancelamento. Avisos do Node sobre depreciação e cores.
- [Perda de comunicação](../../tools/guidance_link_loss.py) usa um cliente local com leitura suspensa e telemetria contínua. [Permanência](../../tools/background_soak.py) usa Edge headless, FastAPI, relógio real, autoridade e watchdog de produção, adaptador simulado e dados sintéticos. Execuções separadas com --mode assist e --mode auto. O navegador recebe comandos de troca de aba, troca de contexto, minimização e congelamento por sete segundos em ciclos. O relógio JavaScript é suspenso. A bancada interrompe /api/live, mantém /api/pilot e injeta SAS depois de 315 s. Exige devolução, eixos neutros, novo arm e activate manuais e liberação por Esc. O ensaio verifica o transporte e a sequência de decisões. Não reproduz a dinâmica física do voo, o foco do executável KSP nem uma janela gráfica real do Windows.
- A preparação da bancada exigiu aguardar a mudança de estágio simulada, inicializar o SAS do adaptador e criar contexto explícito no Edge. Em uma rodada com múltiplas bancadas e regressão concorrentes, houve expiração de comandos e falhas de validade em vários processos na mesma janela de tempo. Duas execuções já tinham superado 302 s, mas não completaram a sequência do SAS. A causa da latência comum não foi medida. Essas rodadas foram descartadas para aprovação. As tolerâncias permaneceram inalteradas.

## Resultado final · aprovação offline

| Modo | Relógio da página suspenso | Ciclos de janela e aba | Lotes guiados | Escritas simuladas incluindo neutro |
|---|---:|---:|---:|---:|
| Assistido | 302,588 s | 43 | 1.539 | 4.620 |
| Automático | 302,489 s | 43 | 1.539 | 6.159 |

Ambas as execuções finais passaram com o transporte supervisionado, sem a suíte concorrente. Houve uma queda do monitor por execução. A primeira devolução ocorreu por SAS, com os eixos em zero. Após rearme e ativação manuais, Esc gerou a segunda devolução. Somente o automático escreveu potência. Não houve liberação intermediária nem retomada guiada automática.

A regressão manual separada, anterior ao ajuste do tempo de fechamento, durou 301,159 s ativas com dez quedas do monitor e nenhuma escrita. A regressão completa de Python e Edge foi repetida com o transporte final. Os resultados qualificam a versão para publicação de software. A validação operacional continua pendente e a missão permanece NO GO.
