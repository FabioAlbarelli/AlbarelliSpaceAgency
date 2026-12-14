# ASA Flight Control v0.3.2 — Flight Dynamics & Trajectory Predictor

13/12/2026 · Base 10d67a5 · Entrega offline para o Kerbal Space Program. Não houve lançamento, comando ao jogo ou alteração de campanha.

## Implementação

O [núcleo físico](../../docs/flight-dynamics.md) recebe configurações congeladas. O [preditor](../../docs/trajectory-predictor.md) executa cenários verticais, inclinados e orbitais, calcula eventos, extremos e variações, e retorna estruturas reutilizáveis. O servidor usa um processo local independente por execução, sem conexão com kRPC. Os dados de origem já estão registrados na máquina. O modo CLI, a interface de pilotagem, o coletor e os arquivos históricos foram preservados.

A Engenharia ganhou oito seções internas. A simulação permite selecionar perfil, corpo, condições iniciais, potência, atitude prescrita, aerodinâmica e separação inerte opcional. A interface restaura duas previsões para comparar ou sobrepõe um voo histórico. A consulta de ambiente pode obter 41 níveis do corpo atual em uma nova inspeção passiva.

## Modelo e limitações

Gravidade central −μr/|r|³, superfície esférica, rotação planetária, velocidade relativa ao ar e q = ρv²/2. Arrasto Cd A q, vazão F_ref f/(g₀ Isp_ref), empuxo pela vazão e pelo Isp interpolado em pressão. RK4 divide o passo nas mudanças prescritas. Propagação nominal com metade do passo base, comparação de convergência e bisseção no raio de referência. As equações e bases estão nos documentos técnicos vinculados.

Um motor por cenário propulsado. Sem rede de alimentação, aerodinâmica de seis graus de liberdade, vento, relevo, aquecimento, sobrevivência, lançamento automático ou execução de comandos. A interseção com ASL não indica um pouso. A aproximação de Isp depende da inspeção de origem. A avaliação do Swivel somente verifica coincidência matemática de altitude, velocidade, astro e componente identificado.

## Evidências

- [Validação numérica](../../docs/simulation-validation.md) com 66 testes Python aprovados na suíte, incluindo 14 do novo módulo. Fechamento da órbita ideal a menos de 1 cm com passo de 5 s. Compilação TypeScript e Vite e verificação de dependências aprovadas.
- Onze testes Playwright no Edge. O teste frontend/tests/simulation.spec.ts registra screen7.png com os controles e screen8.png com o resultado nominal. As capturas são locais em frontend/test-results e não integram o Git. O teste verifica oito gráficos, leitura da previsão, curvas A e B, histórico ASA-003 disponível nesta máquina e largura de 390 px. O seletor de previsão recebeu rótulo acessível explícito e a contagem exclui ícones SVG.
- Três medições do cálculo completo de 150 s deram aproximadamente 220 ms por execução, sem incluir inicialização de processo, disco e renderização. O tempo do coletor simultâneo a uma simulação não foi medido no KSP. Consulta atmosférica detalhada exercitada com fixture.
- [Calibração e resíduos](../../docs/model-calibration.md) por reconstrução curta com sinais observados. ASA-001 só como referência sólida. ASA-002 e ASA-003 forneceram CdA exploratório de 0,445 m². Na ASA-004 reservada, a mediana inferida de 0,839 m² mostra a limitação do modelo inclinado. A ASA-005 confirmou a massa adicional de 40 kg em MonoPropellant, excluída do combustível do Swivel.
- Na comparação retrospectiva com a ASA-003, o cenário vertical ficou 2,31 km abaixo do apogeu, com velocidade máxima cerca de 1,15 m/s maior e q máximo 24,4% menor. A aproximação atmosférica de cinco níveis e a ausência de separação são fontes de erro. Não atribuir causalidade única. O intervalo de sensibilidade não é probabilístico.

## Validação prática proposta

Abra Engenharia, Simulação e selecione a previsão A a98a2de1c7e64c8ca73efeeb465b23c0. Verifique origem ASA-005, contexto e hipóteses. O [plano ASA-006](../../missions/plans/ASA-006.md) propõe reutilizar o Explorer IIb Rev. 01. O cenário de referência prevê apogeu de 35,5 km em cerca de 100 s, extremos de 31,6 a 40,1 km, esgotamento em 21,89 s e q máximo próximo de 96 kPa. Não atravessa a janela do Swivel. Após eventual voo autorizado, escolher o histórico em B e avaliar os critérios por MET sem recalibrar a previsão original.

## Próxima etapa

Antes da v0.3.3, medir o efeito do perfil detalhado, conferir a hipótese de alimentação e confrontar a previsão com a ASA-006. Recomenda-se que o planejador futuro consuma incerteza e validade dos dados, recuse inferir contratos oficiais e mantenha alternativas separadas da atuação. Nenhum planejador ou otimizador foi iniciado.
