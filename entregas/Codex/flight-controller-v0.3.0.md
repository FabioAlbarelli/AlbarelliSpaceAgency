# ASA Flight Control v0.3.0 — Flight Controller

13/12/2026 · Pilotagem manual pelo navegador local. Testes automatizados aprovados. Atuação no KSP pendente de autorização específica.

## Entrega

A nova aba reaproveita o horizonte e os indicadores de voo. Mostra missão, revisão, UUID, veículo e ID kRPC. Potência com seleção e cinco atalhos, três eixos independentes, neutro, SAS manual, RCS, trem, freios, luzes e estágio com confirmação individual. Cada painel separa solicitação e observação. O jogador pode liberar por botão ou Esc.

FastAPI mantém o coletor único. O canal WebSocket de pilotagem verifica origem e restringe a autoridade a uma aba. A máquina de estados inicia passiva e exige armar e ativar. O backend valida limites, geração, ordem, idade, disponibilidade da telemetria, cena e veículo. O watchdog revoga a autorização. A caixa-preta local registra as operações e motivos de rejeição. Nenhum comando é recuperado após reconexão. Interfaces para seis grandezas foram definidas sem implementação de PID, MechJeb, AutoPilot ou lançamento autônomo.

A tela de contratos distingue consulta ao kRPC e critérios manuais persistidos localmente. As condições iniciais do Swivel e TD-12 e a posição de 169.624 fundos, 48,4 de ciência e dois contratos pendentes vieram da coordenação. O acompanhamento de altitude, velocidade, situação e componente é estimado. O ASA não aceita contratos nem deduz conclusão.

## Evidência histórica

Último voo identificado como [ASA-004](../../missions/ASA-004.md), ASA Explorer IIb Rev. 01, versão passiva 0.2.2, sessão e94eeec5c68041c68ddd50a8f655162a. As 1.099 amostras indicam ápice de 8.228,24 m ASL e contato com a água em MET 197,45 s. O maior intervalo UTC foi de 235 ms apesar dos marcadores individuais de atraso. Tripulação, recuperação, ganhos e cumprimento de contratos permanecem sem confirmação. Os nove CSVs históricos permaneceram locais. A ficha registra a cronologia e o hash da sessão.

## Validação

| Categoria | Resultado |
|---|---|
| Python | 44 testes aprovados por unittest discover -s tests, incluindo 15 do novo módulo. Adaptador simulado, relógio controlado, API, origem, exclusividade, troca de veículo e cena, perda, reconexão, limites, estágio, diário e transferência. Uma leitura lenta após confirmação invalida o envio vencido. |
| Interface | TypeScript e Vite compilaram. Nove testes Playwright no Edge aprovados. Incluem navegador com transporte simulado, Esc, atalhos, eixos, sistemas, estágio e condições. Grade do horizonte corrigida após inspeção e testada com quatro painéis alinhados em Full HD. Verificação de largura também em 390 px. |
| Histórico | Leitura da ASA-004 e regressão com as três sessões da ASA-003. Histórico não habilita atuação. |
| Ambiente | pip check sem inconsistências. Ajuda CLI, inicialização local na porta 8001, reutilização da instância e encerramento verificados. Scripts preservados. |
| KSP real anterior | A coordenação aprovou visualmente a atitude do navball da 0.2.2 em voo. |
| KSP real 0.3.0 | Nenhum comando enviado, lançamento ou alteração da campanha. API 0.8.0 inspecionada localmente. Desempenho, motores, respostas físicas e transferência real ainda pendentes. |

## Antes do primeiro uso

Siga o [ensaio em solo e a matriz kRPC](../../docs/pilotagem.md). Potência e sistemas persistem ao liberar. O neutro dos eixos usados depende da comunicação. Uma chamada já enviada pode ter efeito mesmo sem confirmação. Após falha, reassuma no jogo, verifique a nave e confronte o [diário com a telemetria](../../docs/telemetria.md). Não repita um estágio incerto.
