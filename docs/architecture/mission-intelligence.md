# Computador de voo orientado a missões no KSP

**O comandante define o objetivo. O sistema planeja, avalia, pilota, protege e executa. A telemetria valida.**

A 0.3.1 entrega os dois catálogos passivos e funções escalares independentes. A 0.3.2 implementa [Flight Dynamics](../flight-dynamics.md) e [Trajectory Predictor](../trajectory-predictor.md) offline. O adaptador src/forecasts.py extrai uma configuração da inspeção. O processo src/offline.py só recebe JSON e retorna estruturas calculadas, sem objetos ou canais do KSP. O tempo da previsão é relativo ao início simulado. A atuação manual e o histórico existentes continuam separados. As demais linhas definem contratos futuros de software.

| Módulo | Consome | Produz e delimita |
|---|---|---|
| [Planetary Intelligence](../planetary-intelligence.md) | catálogo e consultas kRPC | Corpo, atmosfera, referenciais e domínio da consulta |
| [Vehicle Intelligence](../vehicle-intelligence.md) | vínculo do coletor e árvore de peças | Configuração observada, limites, capacidades e previsões identificadas |
| Flight Dynamics | corpo, configuração, estado, entradas hipotéticas | Derivadas de estado e esforços com hipóteses físicas |
| Trajectory Predictor | dinâmica, estado inicial e cenários | Séries por tempo relativo, eventos previstos, margens e incerteza |
| Mission Planner | objetivos, catálogos e previsões | Viabilidade, alternativas e plano versionado para aprovação |
| Navigation | amostras carimbadas e referenciais | Estado estimado com validade, qualidade e incerteza |
| Guidance | plano autorizado, estado, previsões | Referências de movimento com limites e validade |
| Flight Controller | referências e estado | Propostas matemáticas por canal, sujeitas à autoridade do backend |
| Safety Supervisor | envelope, estado, previsões e contingências aprovadas | Restrições, veto ou solicitação de contingência |
| Mission Executive | plano, autorização, eventos e veto | Fase, transições justificadas e solicitações de execução |
| Flight Analysis | plano, previsões congeladas, CSV e diário | Resíduos por UT, explicação das divergências e evidências |

Os consumidores recebem registros serializáveis sem objetos remotos. Usar versão de esquema, identificadores de missão, revisão, configuração, sessão, UT em segundos, UTC de aquisição e frame explícito para vetores. Medidas usam value, unit, source e quality. Ausência usa null. Estados futuros acrescentarão incerteza e prazo de validade. Séries referenciam o estado e a versão do modelo que as produziram. Nenhuma leitura de arquivo concede autoridade. Os módulos analíticos não importam o canal de escrita. O adaptador Python permanece o único ponto de atuação.

## Objetivos futuros

Um objetivo contém tipo, alvo, astro, parâmetros SI, lista de condições mensuráveis com operador, limite, tolerância, duração quando pertinente, prioridade, restrições, origem e evidência exigida. Vincular o plano à configuração e à política de contingência aprovadas. Invalidar premissas após mudança relevante. Tempo sozinho não comprova sucesso.

- Contratos partem dos objetivos ativos do jogo. Identificar lacunas, pedir complemento manual e verificar compatibilidade do veículo. Avaliar estratégias e condições ao longo das previsões. Acompanhar critérios e manter confirmação oficial separada das estimativas.
- Missões personalizadas podem incluir voo atmosférico, suborbital, órbita, transporte de carga, encontro, acoplamento, estação, transferência interplanetária e recuperação. Exemplo de objetivo composto para um módulo de estação em Kerbin com periastro e apoastro de 100.000 m ASL, inclinação de 0 rad e tolerâncias a aprovar. Sem tolerâncias ou dados essenciais, registrar pendência.

## Segurança futura

Ordem de prioridade obrigatória. Preservar tripulação, proteger a integridade do veículo salvo descartes previstos, manter ou recuperar controle, cumprir objetivos e otimizar recursos. Avaliar aquecimento, pressão dinâmica, limites estruturais, aceleração, estabilidade, ângulo de ataque, combustível, autoridade, terreno, colisão, desvio da missão, falhas, separação e condições de abertura de paraquedas.

A orientação na reentrada dependerá da normal protegida identificada na peça e do escoamento incidente no mesmo referencial. O eixo longitudinal é insuficiente. Uma contingência deve ser válida para a configuração e estar autorizada. Correções dentro do objetivo e mudanças estratégicas têm permissões distintas. Nenhum procedimento de emergência universal, dependência de LLM em tempo real ou execução autônoma nesta versão.

## 0.3.3 · parecer consultivo

O [Safety Manager e o Recovery Manager](../flight-safety.md) recebem amostras e dados passivos. O parecer sai no WebSocket de observação sem caminho para Authority. O supervisor com veto permanece futuro. Histórico, inspeção e previsão não concedem atuação.

## 0.3.3.1 · preparação orbital

Inspections separa o resultado da geração corrente do arquivo histórico. As falhas opcionais usam contexto local da varredura. src/readiness.py recebe parâmetros escalares e uma sequência de queimas para calcular [orçamento ideal](../orbital-readiness.md). A rota de estudo do Explorer III é independente do coletor, prognóstico de trajetória e autoridade de voo.

## 0.3.4 · orientação experimental

[Guidance](../ascent-guidance.md) calcula propostas vetoriais e margem de energia a partir da telemetria, sem acesso ao adaptador. A autoridade exclusiva do backend valida o GO, vínculo, envelope, modo e cancelamento. O ciclo de watchdog aplica apenas propostas atuais autorizadas. O contexto passivo continua fora da gravação. Replays e simulação usam a mesma lógica pura sem conexão com o jogo.

## 0.3.4.2 · titular e execução

A aba continua sendo titular exclusiva. O executor de eixos é o backend após a autorização assistida ou automática. O automático também assume potência. A autorização troca a geração dos tickets. A execução progride por UT nova e só um lote concluído pode renovar o prazo guiado de 1,6 s. Heartbeats da interface não o renovam. Sem amostra recente o limite de 550 ms prevalece. O transporte do iniciador usa ping e pong nativos, independentes do agendamento da página. A detecção de desconexão chama lost. A reabertura cria um novo titular potencial, sem recuperar uma autorização anterior. [Matriz de eventos](../ascent-guidance.md#orientação-em-segundo-plano--0342).

## 0.3.5 · lançamento

[Launch](../../src/automated_launch.py) decide a próxima transição por UT. Authority mantém propriedade, escrita, watchdog e diário. A atualização de inventário só conserva a autorização quando o contador esperado chega na mesma conexão kRPC, sessão e veículo. A inspeção histórica não autoriza comandos. O PID e a projeção permanecem em Guidance. [Sequência e limites](../../entregas/Codex/automated-launch-v0.3.5.md).
