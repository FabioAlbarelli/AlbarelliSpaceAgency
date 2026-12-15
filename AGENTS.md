# Diretrizes ASA

Antes de cada tarefa, leia README, ROADMAP, CHANGELOG, docs, os três arquivos de memory e as fichas relevantes em missions e vehicles. Confira entregas anteriores. Aplique as lições registradas.

Registre toda descoberta, falha relevante, correção, decisão arquitetural e melhoria. Separe detalhes do KSP em MEMORY e LESSONS_LEARNED das práticas reutilizáveis em DEVELOPMENT_STANDARDS. Atualize histórico, testes e relatório em entregas/Codex. Relacione missão, versão, veículo, sessões, evidências e algoritmos.

Na v0.1.0 somente leitura. Preserve ambiente e campanhas. Sem comandos de voo, MechJeb ou AutoPilot. Mantenha dados brutos e binários fora do Git. Publique somente com autorização explícita. Revise arquivos e metadados para proteger dados pessoais e credenciais.

## Identificação obrigatória de veículos

Antes de orientar a montagem de qualquer novo foguete, aeronave, satélite ou veículo terrestre, apresente sempre um nome e uma descrição prontos para copiar no editor do KSP. A descrição deve identificar a agência, veículo, revisão, missão, classificação, objetivos e modo de controle; inclua propulsão e status quando pertinentes. Mantenha a identificação consistente com as fichas em vehicles e missions. Em melhorias de um veículo existente, atualize a revisão e a descrição conforme necessário.

## Inteligência de missões

A partir da 0.3.1 preserve o [modelo modular](docs/architecture/mission-intelligence.md), as [convenções SI e de referenciais](docs/architecture/reference-frames.md) e o esquema histórico de inspeções. Mantenha as consultas passivas fora do caminho crítico de gravação. Preserve a pilotagem manual da 0.3.0 e a autoridade exclusiva do backend. Não conceda atuação por inspeção, histórico ou previsão. Diferencie relatos, observações, cálculos, estimativas e lacunas. A evolução do roadmap exige incrementos autorizados e verificáveis.

## Operações com o jogador

É obrigatório seguir o [protocolo ASA](docs/operations/standard-operating-procedures.md) em cada instrução operacional. Inclua identificador, ambiente, pré-condições, sequência ordenada, resultado esperado, parada e contingência. Explicite cada transição de ambiente. Confirme pré-condições e autorização antes de ações irreversíveis. Durante fases críticas comunique apenas o bloco curto em curso. Distinga pausa, ignição, separação e recuperação, assim como intenção, comando enviado, observação e resultado confirmado. Nunca presuma execução nem converta estimativas em confirmações. Priorize a tripulação.
