# ASA Flight Control v0.2.2 — Flight Display Refinement

13/12/2026 · Base v0.2.1, commit 9604d81 · [ASA-003 e sessões](../../missions/ASA-003.md) · [ASA Explorer IIb, revisão 01](../../vehicles/ASA-Explorer-IIb-01.md).

## Diagnóstico e entrega

Na 0.2.1 o horizonte plano usava deslocamento por pitch e rotação por roll, sem representar o rumo na esfera. A proximidade da vertical compromete dois ângulos de Euler. A 0.2.2 acrescenta duas leituras de direção local e projeta uma esfera com horizonte curvo, paralelos, meridianos, referências cardeais e mira fixa. A base primária usa frente e direita da nave expressas em zênite, norte e leste. O histórico local sem esses vetores usa uma reconstrução estimada por pitch, heading e roll. [Transformações, convenções e limites](../../docs/mission-control.md).

A versão anterior reduzia gravação à chegada de uma linha nos últimos dois segundos e perdia o horário ao receber mensagens de estado. Agora o backend preserva o tempo da última gravação, informa pausas e separa espera, falha, conexão e atraso. A presença do processo KSP x64 no Windows é um indício independente do serviço kRPC. O navegador acompanha o próprio canal. A marcação de dados inclui indisponibilidade, atraso individual, valor inválido, estimativa e suspeita. Eventos recebem horário, categoria e destaque. Paraquedas exigem estado explícito da API.

Observações manuais ficam no histórico local por missão, com UUID e MET quando associados. Contratos identificam a fonte kRPC, limitações, estado dos objetivos e recompensas condicionais. Resultados comerciais da ASA-003 permanecem sem confirmação. Nenhum comando de voo, alteração de campanha ou piloto automático.

## Arquivos e compatibilidade

- Núcleo em src/asa.py, src/collector.py, src/analysis.py e src/web.py. Novas colunas documentadas no [dicionário](../../docs/telemetria.md). CLI e histórico mantidos, sem migração dos CSVs.
- Novos frontend/attitude.ts e frontend/operations.tsx. Revisados instrumentos, tela principal, modelo, estilos, versão do pacote e lockfile. Arquitetura FastAPI, React, REST e WebSocket local preservada, sem novas dependências.
- Testes em tests/test_display.py, frontend/tests/attitude.spec.ts e frontend/tests/control.spec.ts. Fichas, índice de veículos, README, documentação operacional, ROADMAP, CHANGELOG e memória atualizados.

## Testes automatizados da 0.2.2

- 29 testes Python aprovados com unittest. Cobertura de API, conexão, exclusão de duplicatas, relógio monotônico, idade por stream, pausa, gravação simulada de eixos e paraquedas, lacunas UTC, notas isoladas por missão e persistência após reabrir a aplicação. pip check sem conflitos e ajuda de Iniciar.bat --cli verificada.
- Compilação TypeScript e Vite aprovada. Oito testes Playwright aprovados, incluindo três de geometria sem navegador. No Edge foram exercitados reconexão, abas, reprodução, notas, contratos simulados e sinalização de dados. Inspeção do painel em 1920 × 1080 e teste de largura a 390 px. Servidor de teste em 127.0.0.1 porta 8001 encerrado. Avisos de depreciação do Node não interromperam a suíte.
- Uma gravação em diretório temporário vazio falhou porque faltava o diretório pai. O cadastro passou a criar a árvore completa. Seletores de texto genéricos tornaram-se ambíguos com os novos rótulos. Os testes passaram a exigir correspondência exata. A leitura exploratória de MET encontrou campos vazios nas últimas duas amostras do personagem, mantidos como ausências.

## Validação com histórico

Os três CSVs da ASA-003 somam 1.933 amostras. A sessão principal 30928dd5 tem 1.711, das quais 1.088 com módulo de pitch acima de 85°. O painel seleciona a série mais recente com voo, evitando abrir por padrão o último registro curto de solo. O replay verificou 37.803,02 m ASL em MET 103,34 s, avisos na vertical e decolagem. O evento de ápice ocorreu em 103,74 s. O teste específico é pulado quando o CSV privado está ausente. Os SHA-256 dos oito CSVs da agência foram preservados.

O intervalo de 15,833 s UTC entre MET 22,12 e 22,82 s corresponde a 0,70 s UT. Isso explica a possibilidade de alerta pelo limiar antigo. Não há evidência suficiente para classificar a causa. As sessões seguintes, df1c16e9 e fde2c3a8, foram examinadas separadamente. Nenhuma evidência histórica permite afirmar abertura de paraquedas ou cumprimento de contratos.

## Validação ao vivo informada pela coordenação

Durante a ASA-003 com a **0.2.1**, conexão, identificação do veículo, gravação e eventos funcionaram. A coordenação relatou discrepância de atitude e estados pouco claros. A recuperação, a ciência e os saldos foram registrados na ficha como confirmações do jogo.

## Pendências ao vivo da 0.2.2

KSP fechado durante o desenvolvimento. Conferir a projeção dos eixos, sentido do roll e comportamento na vertical lado a lado com o jogo. Verificar atraso por sensor, pausa e retomada, troca de veículo, indisponibilidade do kRPC, abertura parcial e completa dos paraquedas, contratos e impacto em FPS. Os vetores de referência e os estados de paraquedas novos não existem nos arquivos da ASA-003. A validação histórica não mede a fidelidade desses streams no jogo.
