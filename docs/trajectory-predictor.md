# Previsão offline · 0.3.2

## Engenharia

A navegação interna separa visão geral, corpos celestes, veículo, propulsão, estágios, segurança, análise de voo e simulação. A visão geral mantém os dados recolhíveis. Para refazer um perfil, selecione a inspeção detalhada antes de iniciar a leitura do corpo atual. A simulação funciona com os arquivos locais e dispensa conexão com KSP.

1. Selecione o perfil registrado e um astro de seu catálogo. Confira se o inventário e os recursos representam a configuração desejada. Uma cópia nova do repositório não contém inspeções privadas.
2. Escolha vertical, inclinado ou orbital. Informe altitude ASL, latitude, longitude, rumo, duração e passo. Informe desvio final da vertical e tempo de rampa para o inclinado. No orbital defina velocidade ou use a opção circular e deixe a radial em zero.
3. Revise fração de alimentação, potência, Cd e área. Campos opcionais vazios deixam o evento fora do horizonte. Se houver separação, indique instante, massa descartada e nova área. Não separe durante a queima.
4. Calcular e salvar cria um registro independente. Previsão A recupera um registro existente. Comparar com B aceita outra previsão ou um voo local por MET. Os valores do formulário representam a próxima execução. A configuração do resultado está no registro congelado.
5. Azul indica previsão A, amarelo indica a série B. Os gráficos mostram ASL, velocidade de superfície, velocidade vertical, massa, empuxo, TWR, pressão dinâmica e ASL por alcance. A projeção por alcance compara apenas previsões. No histórico, verifique sessões, lacunas e épocas antes de interpretar resíduos.

## Contrato de software

src.predictor.propagate(world, craft, scenario) calcula uma curva. predict com os mesmos argumentos calcula a versão nominal refinada, convergência, extremos e sensibilidades. São funções determinísticas sem efeitos de escrita. O processo isolado src.offline recebe apenas o objeto inputs por JSON. A API FastAPI serializa uma simulação por instância, limita a 10.000 passos base, 90 s de processamento e 1 s de passo base propulsado. Não há ajuste em tempo real.

- GET /api/forecasts lista perfis disponíveis e previsões.
- POST /api/forecasts recebe Request de src/forecasts.py em JSON com profile, body e parâmetros, usando o mesmo cabeçalho X-ASA das demais operações locais. A entrada da interface usa graus e é normalizada para radianos antes da integração.
- GET /api/forecasts/{id} lê o registro preservado. IDs são UUIDs em hexadecimal. Os arquivos em telemetry/forecasts usam esquema 1 e gravação atômica. Incluem UTC, versão, valores planetários e veiculares usados, referência da inspeção, condições, parâmetros, hipóteses, séries, eventos e diagnósticos.

Para reproduzir, use o código da tag correspondente ao campo version e entregue o campo inputs a src.offline.replay. Compare os resultados depois de normalizar tuplas como listas JSON. Não dependa de uma inspeção atualizada. Resultados calculados não retornam ao coletor nem recebem autoridade.

## Interpretação

A órbita osculante usa energia ε = |v|²/2 − μ/r, momento angular específico h = |r × v|, e = √(1 + 2εh²/μ²), periastro h²/[μ(1+e)] e apoastro −μ(1+e)/(2ε) em órbitas ligadas. Altitudes subtraem R. A inclinação mede o ângulo do polo orbital relativo ao equador com sinal corrigido para a base canhota. Momento angular nulo deixa a inclinação indefinida. Um periastro dentro da atmosfera ou da esfera é uma propriedade geométrica. A lista de eventos identifica o cruzamento efetivo durante a propagação.

O avaliador de janela intersecta os intervalos lineares de altitude e velocidade dentro de cada par de amostras. Para o caso conceitual do Swivel verifica Kerbin, presença estimada da peça, 57.000–63.000 m e 210–400 m/s de superfície simultaneamente. O resultado não prova disponibilidade do contrato, acionamento, estado da peça após descarte ou conclusão no jogo. Nenhuma otimização. Futuros objetivos poderão usar as mesmas séries para distância a coordenadas, condições de carga, órbita, manobra ou retorno.

Variações isoladas em relação ao nominal usam Cd ±25%, massa ±1%, densidade ±10%, empuxo ±3%, Isp ±3% e desvio angular ±2°. As últimas três não se aplicam à propagação sem motor. Os extremos incluem o nominal, usam passo base para as perturbações e excluem casos inviáveis com aviso. Não representam confiança estatística, correlações nem todos os extremos conjuntos. Divergências de picos acima de 1% e de uma unidade SI geram alerta de passo. Convergência não elimina erro físico.

## Comparação e integração futura

GET /api/forecasts/{uid}/compare/{flight}?start=0&end=180 usa o identificador de /api/library e segundos MET. Interpola apenas a previsão nos tempos válidos do CSV, sem ajuste temporal. Impede combinação orbital, de corpo, veículo, revisão ou estágio inicial diferentes. Limita resíduos à fase anterior à separação programada, mudança de estágio, sessão, veículo, fase ou salto de massa superior a 10%. Trata a compatibilidade como triagem. Verificar manualmente motor, carga, orientação e origem temporal. Máximos parciais dependem do intervalo. A cobertura estima amostras úteis sobre as esperadas a 5 Hz. Os cartões globais incluem o horizonte inteiro.

Para avaliação futura usar requisições sequenciais com parâmetros explícitos, validar mundo, veículo e cenário, consultar assumptions, quality, error, bounds, sensitivity, events e window por ID. Recusar entradas incompatíveis ou objetivos sem evidência. Um cruzamento simultâneo de altitude e velocidade do Swivel é candidato matemático. O TD-12 requer evidência de estágio e solo fora desse modelo. Segurança e conclusão contratual exigem confirmações próprias. Sem planejador ou autorização de controle.

A 0.3.3.1 mantém os limites da propagação com um só motor. O [orçamento por estágio](orbital-readiness.md) é independente. Falhas de inventário de motores ou listas impedem tratar um inventário parcial como configuração propulsiva completa.
