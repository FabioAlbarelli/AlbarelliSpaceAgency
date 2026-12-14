# ASA Flight Control v0.3.1 — Intelligence Foundation

13/12/2026 · Base 1624878, v0.3.0 · [ASA-005](../../missions/ASA-005.md) · [ASA Explorer IIb Rev. 01](../../vehicles/ASA-Explorer-IIb-01.md)

## Entrega e decisões

O [desenho de onze módulos](../../docs/architecture/mission-intelligence.md) define os contratos de dados e o modelo de missão por objetivo. A implementação limita-se à inteligência planetária e veicular, funções matemáticas e integração passiva. Planejamento, simulação de trajetória, PID e autonomia permanecem futuros.

A Engenharia recebeu consulta atmosférica, catálogo selecionável, indicadores, motores, combustíveis, árvore por IDs, agrupamento de ativação e separação, proteção térmica, recuperação e diagnóstico. A tela mantém a comparação de voos. O registro é identificado como histórico mesmo quando há coleta em curso. A aplicação preserva FastAPI, React, TypeScript, Vite, WebSocket, CLI e atuação manual.

Uma thread de inspeção reutiliza a conexão do coletor web, sem outro coletor. A aquisição não é atômica. Vínculos interrompidos invalidam a consulta. O histórico local de esquema 1 permite comparar configurações. Telemetria, diário, arquivos de campanha, registros de inspeção e binários não acompanham a publicação.

## Evidências e limites da API 0.8.0

A inspeção dos tipos e documentação instalados foi complementada por consultas efetivas ao KSP pausado.

- [Planetary Intelligence](../../docs/planetary-intelligence.md) discrimina propriedades físicas, rotação, relações orbitais, atmosfera, oceanos e superfície. No ponto 0°/0° a 60.000 m ASL de Kerbin, a pressão foi 2,382 Pa e a temperatura 216,93 K. A densidade aproximada por altitude foi 3,818 × 10⁻⁵ kg/m³ e por posição 3,825 × 10⁻⁵ kg/m³. A velocidade do som vem do Flight local. Não se extrapolou para outros pontos.
- [Vehicle Intelligence](../../docs/vehicle-intelligence.md) documenta API, fórmulas e esquema. As massas de estágio vêm da previsão do jogo quando atualizada. TWR medido zero. A soma ideal de motores disponíveis resultou em TWR instalado estimado de 3,976. Nenhum motor foi acionado. O Δv ideal de cerca de 1.049 m/s no grupo 2 pressupõe Isp constante e massas previstas, sem garantia de alcance.
- [Referenciais](../../docs/architecture/reference-frames.md) documentam bases canhotas e convenções angulares. Correção da ordem de seno e cosseno na longitude após teste de eixo canônico. Conferência passiva com três vetores no jogo, desvio máximo inferior a 9,3 × 10⁻⁸.
- Não há evidência suficiente de normal térmica protegida, capacidade efetiva de retorno, estabilidade, alimentação de todos os motores ou comportamento de mods. Perfis de mods e versão do jogo exigem identificação externa quando disponíveis. A leitura não faz inventário de arquivos da campanha.

## ASA-005

A [ficha da missão](../../missions/ASA-005.md) contém UUID, hash, contagens, intervalos e limitações. O comandante confirmou qualitativamente potência, pitch, yaw, roll, SAS e RCS em solo. Foram 2.438 amostras e 62 eventos. Todas as 16 escritas registradas tiveram leitura compatível. Pitch e yaw só tiveram pedidos de neutro no diário. A mediana de 13 ms entre tentativa e envio inclui verificações do backend. A espera deliberada de confirmação impede inferir tempo de resposta físico. Uma pausa revogou a autoridade. Houve rejeição de uma liberação e de um heartbeat. Não há comprovação da transferência efetiva ou de acionamento de estágio.

O Swivel inativo informou throttle_locked falso, independent_throttle falso e propelentes LiquidFuel e Oxidizer. Corrigida a atribuição de potência possivelmente fixa baseada só no booleano. Modulação classificada como estimativa. O contador 3 coexistia com grupos 2, 1 e 0. A interface agora distingue contador e agrupamentos. A imagem da interface do jogo não foi verificada lado a lado. O aviso de campo sem novo callback foi separado do alerta de série parada, sem apagar marcadores ou lacunas.

## Testes e desempenho

| Classe | Evidência |
|---|---|
| Automatizados | 52 testes Python por unittest discover -s tests, incluindo oito novos. API instalada, fixtures com e sem atmosfera, SI, bases, equações, configuração, recuperação, reconexão, persistência e isolamento. pip check sem conflitos. |
| Web | TypeScript e Vite compilados. Dez testes Playwright no Edge, incluindo dados sintéticos, inspeção local pela rota real, leitura offline, resoluções Full HD e 390 px, regressão da pilotagem simulada. |
| Histórico | ASA-003 nos testes de reprodução e ASA-005 correlacionada com o diário local. Nenhum CSV reescrito. |
| Jogo real nesta entrega | Duas varreduras passivas em pausa, 17 corpos e 15 peças. 3,171 e 3,049 s de leitura, sem alteração estrutural detectada. UT mantida em 3.423,809 s. Nenhuma atuação, mudança de pausa ou lançamento. |
| Pendente | Frequência e FPS em voo com inspeção, sistemas modificados, manobras, ajustes sob carga, transferência ao jogador e estágio real. |

Em 15.000 chamadas sintéticas a Collector.publish com linha mínima, a mediana foi 1,4 µs sem leitor e 1,5 µs com leitor bloqueado. Percentil 99 de 3,1 µs nos dois casos. O teste de regressão publica mil linhas enquanto bloqueia a inspeção e troca o vínculo. Essas medições isolam a publicação em memória. Não incluem disco, streams, custo no simulador ou competição real por RPC. As consultas reais em pausa não validam a cadência nominal de 5 Hz em movimento.

A v0.3.0 estava ativa na porta 8001. A tentativa inicial de abrir o servidor de testes não criou nova instância. A validação usou outra porta efêmera restrita ao loopback sem encerrar a sessão do comandante. Durante a validação, uma colisão entre funções de histórico causou HTTP 500 na leitura real. O import recebeu nome distinto e o teste passou a exigir resposta válida.

## Procedimento prático

1. Quando puder encerrar a sessão anterior, finalize a coleta e o servidor antigo. Inicie a versão atualizada com Iniciar.bat após instalação ou compilação. Confira 0.3.1. Não arme a Pilotagem.
2. Sem conectar, abra Engenharia e confira o horário da última inspeção. Em Missões conecte uma coleta com identificação correta. Aguarde o registro automático e verifique corpo, veículo, estágio, peças e horário.
3. Consulte um ponto conhecido e compare densidades por posição e altitude. Escolha um corpo sem atmosfera. Confira a distinção entre ausência e indisponibilidade. Compare os grupos de peças com o editor e o jogo sem acionar estágios.
4. Encerre a coleta e confirme que o histórico continua acessível. Em ensaio futuro autorizado compare cadência UTC, UT, FPS e duração com e sem inspeção. Registre discrepâncias por sessão.

## Recomendação para a v0.3.2

Começar, após autorização, com validação dimensional e cenários de referência offline. Congelar configuração e hipóteses por previsão, comparar resíduos com sessões históricas e quantificar a incerteza de arrasto, massas e condições atmosféricas antes de qualquer integração com atuação.
