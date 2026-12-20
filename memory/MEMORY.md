# Memória ASA

Ambiente de referência em 13/12/2026. KSP 1.12.5.3190 com Making History, Breaking Ground, CKAN 1.36.4 e Module Manager 4.3.0. Python 3.13.17, PowerShell 7.7.1 e Git 2.56.1 conforme ambiente informado.

[ASA-000](../missions/ASA-000.md) confirmou o enlace. A v0.1.0 usa uma conexão TCP local kRPC 0.8.0 protocolo 2. Streams com callbacks evitam bloquear o coletor à espera de cada sensor. Uma conexão por sessão libera as assinaturas em conjunto. O recadastro no estágio atualiza a lista de motores e recursos. O custo é uma lacuna a medir na [ASA-001](../missions/ASA-001.md).

Nenhum piloto automático. O kRPC fornece observações nesta etapa. Consulte [lições](LESSONS_LEARNED.md) e [padrões](DEVELOPMENT_STANDARDS.md).

Abertura do projeto em 13/12/2026. O remoto origin aponta para o repositório público AlbarelliSpaceAgency no GitHub. A referência inicial é main com tag anotada v0.1.0 sob licença MIT. A autorização cobre esta publicação. Nenhuma nova missão, sessão, mudança de veículo ou algoritmo.

13/12/2026 — [ASA-001](../missions/ASA-001.md), Explorer I Rev. 01 recuperado. Quatro sessões 0.1.0, duas cronologias e ápice de 9.325,83 m ASL. A [0.1.1](../entregas/Codex/telemetry-reliability-v0.1.1.md) mantém streams principais entre estágios e separa atitude local. Integração em voo pendente.

13/12/2026 — [ASA-002](../missions/ASA-002.md), Explorer II Rev. 01, sessão 77159224981e4c828b523f1107c96e93 da 0.1.1. Recuperação confirmada, nenhum contrato cumprido. [Mission Control 0.2.0](../entregas/Codex/mission-control-v0.2.0.md) usa PySide6, observação passiva e contratos sob demanda. Sem algoritmo de pilotagem.

13/12/2026 — [Web Mission Control 0.2.1](../entregas/Codex/web-mission-control-v0.2.1.md) substitui o desktop preservado pela tag v0.2.0. FastAPI possui o coletor. Histórico das ASA-001 e ASA-002 reutilizado sem novo voo ou algoritmo. Servidor em loopback com alternativa 8001. Parar.bat encerra a instância.

13/12/2026 — [ASA-003 e UUIDs](../missions/ASA-003.md), Explorer IIb Rev. 01 recuperado. Três sessões da 0.2.1. Máximo ASL de 37.803,02 m. Contratos sem confirmação. [0.2.2](../entregas/Codex/flight-display-refinement-v0.2.2.md) usa frente e direita no referencial local, sinais de coleta e registro manual. Sem piloto automático.

13/12/2026 — Coordenação aprovou visualmente o navball 0.2.2 em voo. Última sessão identificada e94eeec5c68041c68ddd50a8f655162a da [ASA-004](../missions/ASA-004.md), Explorer IIb Rev. 01. Contato com a água confirmado. Recuperação e resultados não determinados.

Posição informada pela coordenação no jogo em 13/12/2026, independente dos ganhos da missão. 169.624 fundos, ciência 48,4 e dois contratos ativos pendentes. LV-T45 Swivel em voo sobre Kerbin entre 57.000 e 63.000 m e 210 a 400 m/s. TD-12 Decoupler pela sequência de estágios em solo em Kerbin.

[0.3.0](../entregas/Codex/flight-controller-v0.3.0.md) inicia pilotagem manual opcional. Simulador de testes apenas. Nenhum ensaio de atuação no jogo autorizado ou realizado nesta entrega. Sem PID.

13/12/2026 — [ASA-005](../missions/ASA-005.md), Explorer IIb Rev. 01, sessão 3220eee034ae4fe28d1cebcd3dd0d9c5 da 0.3.0 em solo. Comandante confirmou resposta rápida a potência, pitch, yaw, roll, SAS e RCS. 16 escritas observadas, somente neutro documentado para pitch e yaw. Transferência efetiva não confirmada. Estágio não testado. Sem lançamento.

[0.3.1](../entregas/Codex/intelligence-foundation-v0.3.1.md) inicia a arquitetura orientada a missões com inspeção passiva. KSP pausado, UT 3.423,809 s, 17 corpos e 15 peças. Dois registros locais na ficha da missão. Sem controle automático. A dinâmica e a previsão permanecem futuras.

13/12/2026 — [0.3.2](../entregas/Codex/flight-dynamics-v0.3.2.md). A inspeção ASA-005 479fcc9c2de649acb2d0b3eef6965507 da 0.3.1 identificou 40 kg de MonoPropellant na cápsula do Explorer IIb Rev. 01. A [ASA-006](../missions/plans/ASA-006.md) não voou. Previsão congelada a98a2de1c7e64c8ca73efeeb465b23c0 com RK4, 35,5 km ASL e faixa exploratória de 31,6 a 40,1 km. Nenhuma atuação nova. A seleção de trajetórias permanece futura.

## 14/12/2026 · 0.3.2.1

Explorer IIb Rev. 01. ASA-006 teste relatado, sessão 2d97d1d4 só em solo. ASA-007 sessão 687d7a87, previsão original 116f1435 v0.3.2 preservada. Pico 37.836,593 m antes da separação. Tripulação recuperada segundo o comandante. Max Q subestimado em 24,40%. [Evidências](../entregas/Codex/physics-calibration-v0.3.2.1.md). Sem confirmação nova dos contratos. ASA-008 proposta a 80%.

## 17/12/2026 · 0.3.3

Retificação do comandante. ASA-007 solo sem CSV atribuído. ASA-008 guiada (687d7a87, rótulo 007) teve acionamentos acidentais ao tentar pausar. ASA-009 b6e02640, acidente revertido com Jeb preservado e responsabilidade compartilhada. ASA-010 fd182f6a (rótulo 0010), Explorer IIb Rev. 01 recuperado, Jeb vivo, 165.644 fundos, 57,3 de ciência, reputação 31 segundo o comandante. [Auditoria](../entregas/Codex/flight-safety-recovery-v0.3.3.md). ASA-011 somente proposta. Nome, descrição e plano de recuperação obrigatórios. Tripulação antes de ciência e contratos. Aplicar o [protocolo](../docs/operations/standard-operating-procedures.md) e preservar cada exceção.

## 18/12/2026 · 0.3.3.1

[ASA-011](../missions/ASA-011.md) · [Explorer III Rev. 01](../vehicles/ASA-Explorer-III-01.md) em solo, sessão fc2ffcda1a7e4d0687279a742d3fc6f6 da 0.3.3. Primeira validação de solo relatada, NORMAL, RECOVERY_READY, Mk16 individual e escudo reconhecidos, checklist operacional, alteração para 2.000 m visível. NO GO mantido pelos planos pendentes. Falha de inspeção com Reliant, sem lançamento. [Investigação e correção](../entregas/Codex/orbital-readiness-v0.3.3.1.md). A validação real da correção está pendente.

## 19/12/2026 · 0.3.4 · ASA-011

[Investigação](../entregas/Codex/ascent-guidance-v0.3.4.md) de fc2ffcda em solo, 7dc5f2ab, 1b9c2cf2 e f6beba3b com ativações e 16aba6a0 e ee144d04 de volta ao solo. Dez inspeções na 0.3.3.1 confirmam leitura do Explorer III Rev. 01 inclusive com Reliant fixo. Em f6beba3b houve rotação antes do empuxo do Swivel, excesso de apoastro, Pe final negativo e EC zero após tentativa de ciência relatada. Campanha de volta à plataforma segundo o comandante, sem recuperação comprovada. [Plano](../missions/plans/ASA-011.md) NO GO. PID próprio e gestão de ascensão, energia e reserva testados offline. Sem comandos reais na entrega.

## 20/12/2026 · ASA-011 · 0.3.4.1

Na v0.3.4 houve três devoluções solicitadas pela mesma conexão na plataforma. O gatilho individual é desconhecido. A queda isolada do monitor reproduziu a falha em bancada. Dados e campanha preservados. [Relatório](../entregas/Codex/control-authority-v0.3.4.1.md).

## ASA-011 · 0.3.4.2 · Background Guidance

Na sessão 68f516c2037746c98994897098fd3043 da 0.3.4.1, o controle manual ativo foi devolvido após 33,708 s por página oculta. O PID já executava no servidor. A 0.3.4.2 separa a renovação guiada do heartbeat manual. [Relatório](../entregas/Codex/background-guidance-v0.3.4.2.md).

## ASA-011 · 0.3.5

O lançamento completo reutiliza o PID e a autoridade em segundo plano. A atualização de inventário após estágio revogava a conexão. Só o próximo estágio solicitado na mesma sessão, conexão e nave preserva a autorização. [Relatório](../entregas/Codex/automated-launch-v0.3.5.md).
