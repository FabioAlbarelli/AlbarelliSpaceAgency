# Histórico

## 0.3.5 — Automated Launch

- [ASA-011](entregas/Codex/automated-launch-v0.3.5.md) com pré-voo automático, uma autorização de ascensão, controle dos dois motores, separação inferior e verificação do corte. Mantidos os modos anteriores.
- Testes de sequência completa, cancelamento, telemetria antiga, perda de empuxo, estágio incerto e vínculo divergente.

## 0.3.4.2 — Background Guidance

- [Ensaio ASA-011](entregas/Codex/background-guidance-v0.3.4.2.md). Assistido e automático mantêm o trecho autorizado em segundo plano. Manual devolve ao perder foco.
- Watchdog de execução independente do JavaScript e ping nativo do transporte. SAS observado no KSP cancela a orientação. Pausa, fechamento do canal e perda de dados revogam sem retomada automática.
- Diário distingue entrada no modo guiado, modo anterior e causa de saída. Proteção contra registro duplicado de revogação durante escrita.

## 0.3.4.1 — 20/12/2026

- [Control Authority](entregas/Codex/control-authority-v0.3.4.1.md) corrige a devolução provocada pela queda isolada do monitor. Preserva exclusividade, watchdog e limites de idade.
- Motivo e classificação da liberação na caixa-preta e em Pilotagem. Ensaio de permanência offline com reconexões.
- Correção da largura do leitor de fichas em telas pequenas.

## 0.3.4 — 19/12/2026

- [Investigação da ASA-011](entregas/Codex/ascent-guidance-v0.3.4.md) em seis sessões preservadas. Retorno à plataforma relatado, missão aberta.
- [Orientação experimental](docs/ascent-guidance.md) com PID vetorial, fases por telemetria, modulação de potência, corte, reserva e alertas elétricos. GO no backend, autorização por trecho, cancelamento, gráficos e diário em Pilotagem.
- Replay observador, simulação dinâmica e regressão web. Ensaios reais pendentes.

## 0.3.3.1 — 18/12/2026

- Inspeção do Reliant sem chamadas incompatíveis de gimbal, diagnóstico parcial por campo e isolamento do histórico em Engenharia.
- [ASA-011 em solo](missions/ASA-011.md), ficha do Explorer III e estudo offline de Δv por estágio e reserva de desórbita. [Relatório](entregas/Codex/orbital-readiness-v0.3.3.1.md).

## 0.3.3 — 17/12/2026

- Segurança consultiva, leitura passiva de recuperação, reserva de altura e integração vertical, painel com som opcional e checklist. Sem alteração das permissões de pilotagem.
- Correção de identidade ASA-007/008 e ASA-0010, replays ASA-009/010, proposta ASA-011 e [relatório](entregas/Codex/flight-safety-recovery-v0.3.3.md).

## 0.3.2.1 — 14/12/2026

- Interpolação linear, logarítmica e monotônica, perfis rastreáveis, novos sinais passivos e calibração opcional ASA-003.
- Comparação por MET, eventos, cobertura, tolerâncias, resíduos e alcance histórico. Massa antiga isolada da estatística.
- [Auditoria ASA-006/007](entregas/Codex/physics-calibration-v0.3.2.1.md), protocolo operacional e proposta ASA-008. Sem alteração de autoridade manual.

## 0.3.2 — 13/12/2026

- Propagação 3D offline por RK4, perfis atmosféricos, propulsão limitada, eventos, órbitas e sensibilidade determinística.
- Engenharia com navegação secundária, simulação, oito gráficos e comparação com registros locais. Inspeção detalhada opcional do astro atual.
- Balanço de massa da ASA-005, reconstruções históricas e [proposta ASA-006](missions/plans/ASA-006.md). [Relatório](entregas/Codex/flight-dynamics-v0.3.2.md).

## 0.3.1 — 13/12/2026

- Catálogo do universo do KSP, perfis atmosféricos e inspeções passivas de veículo, componentes e estágios na Engenharia. Histórico local versionado e comparação de configurações.
- Matemática SI, convenções de referenciais e arquitetura de missões. Sem execução autônoma.
- [ASA-005](missions/ASA-005.md) analisada. Revisadas a classificação do Swivel, a leitura do contador de estágios e a distinção entre atraso de um sensor e interrupção da série. [Relatório](entregas/Codex/intelligence-foundation-v0.3.1.md).

## 0.3.0 — 13/12/2026

- Pilotagem manual opcional, exclusiva por aba, com autorização em duas etapas, watchdog, liberação e confirmação individual de estágio.
- Registro de comandos e leituras por sessão, CSV com entradas de controle e interfaces para propostas futuras.
- Condições locais de contrato, inventário de componentes, histórico da ASA-004 e validação visual anterior do navball. [Relatório e limites](entregas/Codex/flight-controller-v0.3.0.md).

## 0.2.2 — 13/12/2026

[ASA-003](missions/ASA-003.md) documentada. Navball por eixos locais e reconstrução esférica para arquivos anteriores. Estado de gravação, idade, qualidade por sensor, categorias de evento, notas por missão e origem dos dados de contratos. [Entrega](entregas/Codex/flight-display-refinement-v0.2.2.md).

## 0.2.1 — 13/12/2026

Migração para FastAPI, React e TypeScript. REST, WebSocket, histórico offline, cadastro de missões, fichas Markdown e coleta independente das abas. Inicialização em loopback, trava compartilhada com a CLI e Parar.bat. Interface desktop removida após validação. [Relatório](entregas/Codex/web-mission-control-v0.2.1.md).

## 0.2.0 — 13/12/2026

Mission Control em PySide6, monitor em segundo plano, histórico, cadastro local, replay, comparação, diagnóstico e contratos por leitura. CLI preservada com --cli. CSV adiciona throttle comandado. ASA-002 encerrada. [Relatório e validação](entregas/Codex/mission-control-v0.2.0.md).

## 0.1.1 — 13/12/2026

ASA-001 documentada. Continuidade por estágio e retomada de sessão, atitude local, revisão, eventos e ausências, formatação de terminal e comparação pós-voo em HTML/SVG. kRPC 0.8.0 em leitura.

## 0.1.0 — 13/12/2026

Fundação do monitor de leitura, sessões CSV, reconexão, scripts Windows e testes. Registro histórico da ASA-000. Nenhum algoritmo de controle implementado.

Preparação da edição pública sob licença MIT. Revisão da privacidade dos documentos e das exclusões do Git. Sem mudanças funcionais.
