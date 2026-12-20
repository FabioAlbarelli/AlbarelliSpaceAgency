# Lições do KSP e kRPC

- 13/12/2026 — A tentativa com current_game_scene gerou AttributeError. Em 0.8.0 use conn.krpc.game_scene. Confirmado space_center e paused=True em consulta real. O stream de pausa retornou True a 5 Hz configurados.
- O timeout no sandbox também ocorreu com o servidor ativo. Testar em terminal local antes de diagnosticar o mod.
- A API distingue surface_altitude de bedrock_altitude sobre oceanos. Preservar ambos. Direção e rolagem ficam ambíguas perto da vertical.
- A validação da fundação ocorreu fora da cena de voo. Não atribuir dados sintéticos à ASA-001.

- ASA-001 mostrou que estágio não identifica fim de voo. Ordenar por UTC antes de avaliar UT. Uma regressão impede concatenar o pré-lançamento anterior. Massa inicial transitória de 9.000 kg sem consumo não permite inferir massa de projeto. Conferir estabilidade e recursos. Usar referencial local para atitude e do astro para velocidade. Uma oscilação perto do solo produziu um segundo falso ápice. Exigir subida acima de 5 m/s antes de rearmar a detecção.

ASA-002 confirmou continuidade em 3 → 2 → 1 → 0. Três linhas com inventário parcial na renovação. O transitório de 11.000 kg ocorreu após uma primeira massa plausível. Não descartar apenas a primeira linha. Massa caiu antes do estágio e houve dois períodos de empuxo. Ajuste do motor não garante empuxo. Quatro degraus de ElectricCharge em landed requerem contexto do jogo. Não converter alertas em causas.

0.2.1 — Conexão do navegador e enlace kRPC são estados distintos. Recarregar a aba não deve recadastrar streams ou gerar outro UUID. Dashboard histórico não comprova funcionamento do jogo. Validar custos em FPS, atitude, contratos e continuidade real em outra sessão manual.

ASA-003 — 1.088 amostras da sessão principal perto da vertical. Heading e roll perdem estabilidade. Preferir eixos locais e rotular reconstrução por Euler. UT avançou 0,70 s durante 15,833 s UTC, sem prova de pausa. O máximo ASL precedeu o evento de ápice em 0,40 s. Não unir automaticamente as sessões do veículo e do personagem. O estágio não confirma abertura de paraquedas. O estado de um objetivo não comprova o resultado contratual.

- 13/12/2026 — Na ASA-004 houve 1.086 linhas com stale e intervalo máximo UTC de 235 ms. Campos constantes podem ficar sem callback. Avaliar avanço da sessão e leitura de cada comando separadamente.
- kRPC 0.8.0 mantém throttle após desconexão. A entrada lida pode incluir teclado, SAS e trim e atrasar um passo de física. Ao liberar mantenha a potência e avise o jogador. Releia após avanço do jogo.
- O nome throttle_locked é ambíguo frente à documentação instalada. Priorizar SolidFuel e conferir motores no jogo. Revalidar o veículo após estágio.

- ASA-005 confirmou throttle_locked falso no Swivel líquido inativo, contrariando a leitura literal do texto instalado. Verificar propelentes e ajuste independente, preservar o campo bruto e qualificar modulação como estimativa. Potência solicitada não prova empuxo.
- current_stage 3 coexistia com grupos de ativação 0, 1 e 2. Não corrigir com deslocamento global. Separação e ativação são índices diferentes. O grupo −1 tem significado específico.
- O atraso mínimo de leitura do diário impede medir tempo de resposta físico por simples subtração. Registrar os eventos de relógio e as contribuições de SAS e trim. Pausa pode invalidar liberação e heartbeat ainda em trânsito.
- Kerbin retornou componente Y negativa na velocidade angular e velocidade escalar positiva. Densidade por altitude divergiu da consulta por posição. Validar orientação com eixos canônicos e com o transformador do jogo.

- ASA-005 · 1.500 kg nos três tanques líquidos, mais 40 kg de monopropelente na cápsula. O combustível do Swivel não equivale a massa total menos massa seca.
- ASA-002 e ASA-003 · CdA de referência 0,445 m². ASA-004 inclinada mostrou divergência. Na comparação vertical com ASA-003, q máximo foi subestimado em 24,4% apesar da proximidade de velocidade máxima. Priorizar uma nova inspeção de 41 níveis e registrar orientação e configuração reais. Não extrapolar coeficiente para outros veículos.
- Tratar separação, abertura e orientação como hipóteses explícitas. A previsão offline e a janela matemática do Swivel não constituem evidência de execução contratual.

## ASA-007

Espaço avança estágio. Confirmar foco e pausa, conferir Mk16 separadamente e encerrar coleta antes de recuperar quando seguro. O CSV pode terminar íntegro sem comprovar recuperação. Massa constante pode ser marcada antiga. A densidade equivalente depende da velocidade do ar. Comparar apenas até o primeiro desvio de configuração. Confirmar perfil detalhado no jogo.

## 0.3.3 · ASA-009 e ASA-010

O incidente de Espaço acima pertence à ASA-008 guiada conforme retificação. No Explorer IIb Rev. 01, esperar velocidade abaixo de 200 m/s isoladamente foi um erro. A 353,8 m AGL ainda havia 200,61 m/s. Na repetição, Safe visual após separação, armamento antecipado e ajuste de 2.000 m AGL antecederam o pouso. O estado deployed apareceu com vertical de −146,29 m/s. Armamento, inflação, estabilização, pouso e recuperação são evidências distintas. Não generalizar ajustes do Mk16. Reversão preserva a campanha sem apagar o acidente.

## ASA-011 · Explorer III

No kRPC 0.8.0 o Reliant sem gimbal rejeita leituras de limite e trava. O erro de inspeção é independente do estado da telemetria. O contador 5 na plataforma precede o evento 4. O arquivo de montagem conserva o Mk16 a 1.000 m embora o registro salvo da nave confirme 2.000 m. Conferir ambos a cada nova preparação. TWR instalado somando os dois motores não é TWR de partida. O orçamento ideal e o escudo presente não certificam retorno orbital.

## ASA-011 · Explorer III · 0.3.4

O contador 2 em MET 80,38 não comprovou empuxo até 83,58. A rotação já era alta antes da queima. Examinar vetores e taxa junto de q, massa e aletas descartadas antes de atribuir causa ao gimbal. Heading e roll variam perto da vertical. Ap acima do alvo pode coexistir com Pe negativo e falta de combustível. Na [tentativa C](../entregas/Codex/ascent-guidance-v0.3.4.md) quase 50 EC acabaram em menos de três segundos. A geração durante a queima pode mascarar a margem sem motor. Reservar energia antes de ciência e revalidar o estado após retrocessos de UT.

## 20/12/2026 · ASA-011 · 0.3.4.1

MET zero e valores constantes com callbacks antigos podem coexistir com UT avançando. Verificar a cadência das linhas, a conexão titular e a decisão do backend separadamente. GO automático não implica aprovação do comandante. [Relatório](../entregas/Codex/control-authority-v0.3.4.1.md).

## ASA-011 · 0.3.4.2 · Background Guidance

Na plataforma o botão Ativar não equivale a orientação. SAS ligado observado em voo é sinal de cancelamento, condicionado à disponibilidade do sistema. Verificar resposta local e não inferir neutralização pela indicação de SAS. Pausa é uma contingência distinta. [Relatório](../entregas/Codex/background-guidance-v0.3.4.2.md).

Em sessão ativa, o arquivo pode crescer entre a leitura do hash e a contagem. Comparar o mesmo prefixo binário, com tamanho registrado, sem interromper a coleta.

## ASA-011 · 0.3.5

Distinguir contador, massa após descarte e empuxo efetivo. Esgotamento do Reliant não se aplica ao Swivel. O teste completo detectou o indicador persistente após separação. [Relatório](../entregas/Codex/automated-launch-v0.3.5.md).
