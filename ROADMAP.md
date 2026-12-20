# Próximas etapas

- [x] ASA-000 e fundação v0.1.0.
- [x] ASA-001 manual e análise de confiabilidade v0.1.1.
- [x] ASA-002 e validação offline da continuidade entre estágios da 0.1.1.
- [x] Mission Control passivo v0.2.0 e comparação entre veículos.
- [x] Web Mission Control 0.2.1, execução local com um servidor e coleta independente das abas.
- [x] ASA-003 com enlace ao vivo, identificação, CSV e eventos observados na 0.2.1.
- [x] Revisão de atitude, estados, qualidade e notas manuais 0.2.2, validada com histórico e simulação.
- [x] Navball 0.2.2 aprovado visualmente pela coordenação em voo. ASA-004 documentada.
- [x] 0.3.0 com autoridade manual, caixa-preta, condições locais e testes de atuação simulados.
- [x] ASA-005 em solo com atuação parcial confirmada pelo jogador e inspeção passiva do veículo em pausa.
- [ ] Confirmar transferência efetiva, estágio e respostas em voo em ensaios específicos autorizados.
- [ ] Investigar transientes de massa, carga, FPS, pausas, paraquedas e condições contratuais no KSP.
- [ ] Comparar revisões distintas do mesmo veículo quando disponíveis. Estudos de PID permanecem futuros.

## Direção estratégica

[Arquitetura orientada a missões](docs/architecture/mission-intelligence.md). Cada objetivo pode ser subdividido em incrementos verificáveis. O próximo desenvolvimento exige autorização.

| Versão | Objetivo | Situação |
|---|---|---|
| v0.3.0 | Atuação remota | Entregue, validação parcial |
| v0.3.1 | Inteligência planetária e veicular | Entregue, inspecionada em pausa |
| v0.3.2 | Motor de dinâmica de voo e previsão de trajetórias | Validado parcialmente pela [ASA-008](missions/ASA-008.md), registrada como ASA-007 |
| v0.3.2.1 | Calibração física e procedimentos | Comparação histórica entregue. Validar perfil medido e carga em movimento em futuro ensaio autorizado |
| v0.3.3 | [Segurança e recuperação](docs/flight-safety.md) | Consultivo, replays ASA-009/010. [ASA-011](missions/plans/ASA-011.md) em proposta |
| v0.3.3.1 | [Preparação orbital](docs/orbital-readiness.md) | Inspeção corrigida e orçamento offline. ASA-011 em solo, NO GO. Pendentes validação kRPC, trajetória, retorno e proteção térmica |
| v0.3.4 | [Ascent Guidance](docs/ascent-guidance.md) | PID e ascensão experimental. [ASA-011](missions/ASA-011.md) aberta após três tentativas. Validação offline, ensaio KSP pendente |
| v0.3.4.1 | [Control Authority](entregas/Codex/control-authority-v0.3.4.1.md) | Reconexão do monitor e auditoria de liberações. Validação simulada |
| v0.3.4.2 | [Background Guidance](entregas/Codex/background-guidance-v0.3.4.2.md) | Trecho guiado sob autoridade do backend, cancelamento por SAS e ensaio offline. Validação KSP pendente |
| v0.3.5 | [Automated Launch](entregas/Codex/automated-launch-v0.3.5.md) | Ascensão até o corte para Ap 100 km. Ensaio offline, validação KSP pendente |
| A definir | Planejamento de contratos e missões personalizadas | Futuro |
| v0.4.0 | Controladores matemáticos próprios | Futuro |
| v0.4.1 | Orientação e navegação | Futuro |
| v0.4.2 | Supervisor de segurança e contingências | Futuro |
| v0.5.0 | Execução autônoma de missões suborbitais | Futuro |
| v0.6.0 | Inserção e manobras orbitais | Futuro |
| v0.7.0 | Encontro orbital e acoplamento | Futuro |
| v0.8.0 | Construção e manutenção de estações espaciais | Futuro |
| v0.9.0 | Missões interplanetárias | Futuro |
| v1.0.0 | Sistema integrado de execução de missões espaciais | Futuro |
