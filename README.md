# ASA Flight Control 0.3.5 — Automated Launch

Em **Pilotagem**, [Executar lançamento](docs/ascent-guidance.md#lançamento-automatizado) autoriza a sequência do Explorer III Rev. 01 na ASA-011 até o corte para apoastro alvo de 100 km. O clique inclui autorização de ignição e separação. O perfil é experimental e a campanha permanece NO GO. Sem circularização, desórbita ou recuperação automática.

**Controle manual remoto exige foco.** A ativação manual na plataforma continua sujeita à devolução. Um lançamento, trecho assistido ou automático confirmado no painel como **Backend** pode prosseguir com a janela minimizada ou em outra aba. A conexão de Pilotagem precisa continuar aberta. SAS ligado observado no KSP, pausa ou perda da conexão encerram a orientação. A potência fica no último ajuste. [Comportamento e contingência](docs/ascent-guidance.md#orientação-em-segundo-plano--0342).

Monitor local com pilotagem manual opcional para Windows e Kerbal Space Program 1.12.5.3190. O FastAPI serve a interface React compilada e coleta telemetria independentemente das abas.

## Autoridade de controle

A [Pilotagem](docs/pilotagem.md) identifica a origem e o motivo da devolução. Durante uma reconexão do monitor, a aba titular usa a telemetria válida da mesma sessão recebida pelo canal de controle. A perda do próprio canal de controle continua exigindo nova autorização.

## Orientação de ascensão

[**Pilotagem**](docs/ascent-guidance.md) mostra atitude e potência desejadas e observadas, fases, energia e margem de Δv. O observador inicia sem atuação. Os modos experimentais assistido e automático do Explorer III exigem GO no backend e autorização por trecho propulsivo. Nesses modos por trecho, estágios e circularização permanecem manuais. Validação no KSP pendente.

## Preparação orbital

**Engenharia → Preparação orbital** calcula o [orçamento por estágio e a reserva de desórbita](docs/orbital-readiness.md) do [Explorer III Rev. 01](vehicles/ASA-Explorer-III-01.md). O cenário fixo é independente da nave ativa. A [ASA-011](missions/ASA-011.md) retornou à plataforma segundo o comandante após três tentativas registradas. Missão aberta, NO GO.

Na inspeção, falhas de campos opcionais aparecem por componente. Durante o vínculo apenas a leitura pontual da sessão e estágio correspondentes pode aparecer. O histórico continua disponível offline. [Detalhes da inspeção](docs/vehicle-intelligence.md).

## Segurança e recuperação

A seção **Voo** acompanha a coleta ao vivo. O parecer pré-voo exige verificações automáticas e confirmação local dos planos. Ausência de evidência essencial mantém NO GO. O parecer de Voo permanece consultivo e preserva a autoridade manual. Estimativas de impacto, reserva e velocidade vertical de contato dependem da configuração observada. A legenda Safe vem do KSP quando disponível.

[Modelo, limites e checklist](docs/flight-safety.md) · [ASA-009](missions/ASA-009.md) · [ASA-010](missions/ASA-010.md) · [Preparação ASA-011](missions/plans/ASA-011.md).

## Operação

1. Com Python 3.13, Node.js 22.12 ou superior e npm no PATH, execute `.\Instalar.bat`. A instalação requer acesso aos pacotes, reutiliza .venv, instala dependências fixadas, compila e remove os pacotes exclusivos da antiga interface. Reexecute após atualizar o projeto.
2. Execute `.\Iniciar.bat`. Aguarde o navegador. O endereço inicial é http://127.0.0.1:8000. Se a porta padrão estiver ocupada, a próxima tentativa será 8001. Para escolher outra, use `.\Iniciar.bat --port 8123` ou ASA_PORT. Uma segunda execução abre a instância existente.
3. Sem KSP ou internet, consulte os voos locais em **Missões**. A prévia inicial mostra a maior altitude da sessão mais recente com amostras em voo, ou da última série disponível. CSVs e relatórios HTML permanecem locais e não acompanham o repositório.
4. Para coletar, execute o servidor kRPC 0.8.0 no jogo em 127.0.0.1 porta 50000. Em **Missões**, digite a missão e a revisão e use **Conectar e gravar**. Confira o veículo ativo e a gravação antes da decolagem. Acompanhe **Voo**, compare sessões em **Engenharia** e solicite saldos em **Contratos**.
5. Use **Encerrar coleta** entre voos e `.\Parar.bat` para fechar o servidor e o coletor deste projeto. Fechar a aba mantém a coleta. Registre os UUIDs na ficha da missão.

**Pilotagem** começa em monitoramento. Para assumir, confira a sessão e o veículo, arme e ative explicitamente. Esc ou Liberar ao jogador tenta neutralizar os eixos usados e mantém potência e sistemas. Leia o [procedimento e as limitações](docs/pilotagem.md) antes do primeiro ensaio. O comandante confirmou potência, pitch, yaw, roll, SAS e RCS na ASA-005. Estágio e transferência efetiva ainda aguardam validação.

Consulte o [guia da interface e API](docs/mission-control.md), a [ASA-005](missions/ASA-005.md) e o [relatório da versão](entregas/Codex/automated-launch-v0.3.5.md).

## Engenharia e inteligência de missão

**O comandante define o objetivo. O sistema planeja, avalia, pilota, protege e executa. A telemetria valida.** Essa é a [direção estratégica](docs/architecture/mission-intelligence.md). A etapa atual permite prever trajetórias offline, sem atuação.

Em **Engenharia → Simulação**, selecione uma inspeção local, o corpo e o cenário. Revise as hipóteses antes de calcular. Recupere previsões em A e escolha outra previsão ou voo histórico em B. O histórico da [ASA-006](missions/ASA-006.md) cobre apenas a plataforma. Para reproduzir a [ASA-008](missions/ASA-008.md) (rótulo original ASA-007), selecione A de 14/12 às 21:48:49 UTC e B com sessão 687d7a87, se disponíveis localmente. Ajuste o intervalo MET e os limites experimentais. Use uma inspeção detalhada para o perfil de 41 níveis. A reconstrução ASA-003 é experimental e piorou a previsão de apogeu. Siga o [protocolo operacional](docs/operations/standard-operating-procedures.md). Consulte [dinâmica](docs/flight-dynamics.md), [preditor](docs/trajectory-predictor.md), [calibração](docs/model-calibration.md) e [validação](docs/simulation-validation.md).

Abra **Engenharia** para consultar a última inspeção, inclusive offline. Uma coleta web inicia o reconhecimento automático. Para obter um novo perfil, informe altitude ASL, latitude e longitude e clique em **Inspecionar**. Confira UTC, UT e a identificação da configuração antes de comparar os resultados. A inspeção não envia comandos de voo. Consulte [planetas](docs/planetary-intelligence.md), [veículos e persistência](docs/vehicle-intelligence.md) e [referenciais](docs/architecture/reference-frames.md).

## Instrumentos e registro

A faixa de diagnóstico separa servidor, kRPC, fluxo e gravação. Confira a idade da amostra antes de interpretar valores. O navball usa eixos locais da nave quando disponíveis. A indicação **Euler · estimado** identifica uma reconstrução. Perto da vertical, confira o aviso de rumo e roll.

Em **Voo** ou **Missões**, use **Observações manuais** para salvar notas locais no histórico da missão. **Contratos** separa a consulta à API das condições cadastradas e estimativas locais. Uma recompensa prevista ou o estado de um objetivo isolado não confirma o contrato.

## Desenvolvimento e testes

Na raiz, em um terminal, execute `.\Iniciar.bat --port 8123 --no-browser`. Em outro PowerShell, use os comandos abaixo. O Vite atende apenas 127.0.0.1 na porta 5173 e encaminha API e WebSocket para o backend. Encerre o Vite com Ctrl+C.

```powershell
$env:ASA_PORT = "8123"
npm.cmd --prefix frontend run dev
```

Para testar a versão compilada, mantenha apenas o backend na porta escolhida. A suíte visual usa Microsoft Edge e requer uma instância sem coleta em andamento.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
npm.cmd --prefix frontend run build
$env:ASA_URL = "http://127.0.0.1:8123"
npm.cmd --prefix frontend test
```

## Monitor pelo terminal

1. Com o servidor kRPC 0.8.0 ativo em 127.0.0.1 porta 50000, execute `.\Iniciar.bat --probe`. Autorize a conexão no jogo se solicitado. A consulta termina sem gravar.
2. Execute `.\Iniciar.bat --cli` para ASA-001 ou informe outra missão com `.\Iniciar.bat --cli --mission ASA-002`.
3. Entre em voo manual. Confira o veículo e o caminho do CSV no terminal ASA - Mission Control. Aguarde a primeira leitura antes da decolagem.
4. Encerre com Ctrl+C. Registre todos os UUIDs gerados na ficha da missão.

Execute `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` para testar sem KSP.

Consulte o [dicionário de dados](docs/telemetria.md), a [memória](memory/MEMORY.md) e o [registro de voo](missions/ASA-001.md).

## Código aberto

A versão inicial corresponde à tag `v0.1.0` na branch `main`. O código do ASA usa a [licença MIT](LICENSE). KSP e kRPC são dependências externas com licenças próprias. Instale o jogo e o mod kRPC 0.8.0 separadamente.

## Confiabilidade e pós-voo

Para identificar uma revisão use `.\Iniciar.bat --cli --mission ASA-002 --revision "Rev. 02"`. Encerre o monitor entre voos distintos. O monitor permanece passivo.

Na raiz, gere gráficos SVG e estatísticas em um HTML local, sem dependências adicionais.

```powershell
.\.venv\Scripts\python.exe src/postflight.py --flight "Rev. 01" ASA-001*.csv --output telemetry/voo-01.html
.\.venv\Scripts\python.exe src/postflight.py --flight "Rev. 01" ASA-001_4e*.csv ASA-001_8b*.csv ASA-001_a5*.csv --flight "Explorer II Rev. 01" ASA-002*.csv --output telemetry/voos.html
```

O segundo exemplo requer CSVs de outro voo. Cada --flight recebe um rótulo e padrões relativos a telemetry. Escolha um nome de saída novo. Abra o HTML no navegador. As colunas têm escalas próprias. Confira as sessões antes de comparar. Consulte o [relatório 0.1.1](entregas/Codex/telemetry-reliability-v0.1.1.md).
