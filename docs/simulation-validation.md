# Validação de simulação · 0.3.2

## Execução reproduzível

Na raiz com as dependências instaladas execute `.venv\Scripts\python -X utf8 -m unittest discover -s tests`. Compile com `npm.cmd --prefix frontend run build`. Com o servidor local de teste disponível, defina ASA_URL para a origem correspondente e execute `npm.cmd --prefix frontend test`. Os testes web não exigem acesso ao jogo. A cobertura de leitura de missões e previsões privadas depende de esses arquivos existirem localmente.

## Critérios numéricos

- Queda livre a 700 km do centro por 1 s. Exigir erro inferior a 0,1 mm contra g inicial constante e crescimento da aceleração durante a queda. O limite admite a pequena variação de gravidade nesse segundo.
- Arco radial sem atmosfera com energia inicial conhecida. Comparar máxima ASL com raio de retorno por conservação de energia. Tolerância de 5 mm a passo 0,05 s, acima de g Δt²/8 para o erro de amostragem do pico. Exigir erro de interseção inferior a 10 micrômetros após bisseção.
- Órbita circular sintética de raio 700.000 m com μ = 3,5316 × 10¹² m³/s², sem atmosfera, rotação ou empuxo. Após uma volta de aproximadamente 1.958 s, erro de fechamento medido de 2,337 m, 0,127 m e 0,0073 m para passos de 20, 10 e 5 s. Exigir redução por fator superior a 12 por refinamento, coerente com a ordem quatro, e erro final abaixo de 2 cm. Derivas relativas de energia e momento angular abaixo de 10⁻⁹. Excentricidade abaixo de 10⁻⁶ para acomodar cancelamento na fórmula quadrática.
- Empuxo ideal com gravidade desprezível e Isp constante. Comparar velocidade com g₀ Isp ln(m₀/m₁) a sete casas decimais. Verificar tempo de queima, última massa, ausência de combustível negativo, mudanças de potência e separação configurada. Esse caso analítico não mede precisão no KSP.
- Atmosfera sintética com densidade de 0,5 kg/m³ a 2.500 m, ar a 100 m/s, q de 2.500 Pa e arrasto de 1.000 N. Verificar Mach, perda de energia e cruzamentos de topo. Em rotação, confirmar ar em repouso relativo para lançamento na superfície e sentido do norte. Exercitar entrada inválida, falta de perfil e janela simultânea entre nós.
- Arquivo temporário de teste com perfil sintético. Persistir pela API, remover somente a entrada sintética e exigir igualdade do resultado reproduzido. A previsão local da ASA-006 também foi reproduzida após serialização JSON. Os testes de resíduos verificam dados inválidos, callbacks antigos, descontinuidade temporal e leitura de múltiplas variáveis em iterador de passagem única.

## Evidência operacional

No Explorer IIb, três execuções do núcleo com curva nominal de 150 s, refinamento e doze perturbações levaram cerca de 0,220 s cada. A diferença de máxima ASL entre os passos 0,5 e 0,25 s foi 0,018 m. O desvio retrospectivo frente à ASA-003 foi da ordem de quilômetros. Erro numérico pequeno não valida a física.

A compilação e os testes Playwright no Edge exercitam os oito painéis, campos condicionais, restauração A, seleção B e sobreposição histórica. A submissão do formulário no teste de navegador recebe resposta interceptada de um registro calculado. O processo de cálculo e a gravação reais são testados em diretório temporário pelo FastAPI. A análise de [calibração](model-calibration.md) distingue medições de reconstrução. Permanecem sem validação ao vivo a cadência do coletor simultânea às simulações, o perfil detalhado no jogo e a previsão prospectiva da [ASA-006](../missions/plans/ASA-006.md).
