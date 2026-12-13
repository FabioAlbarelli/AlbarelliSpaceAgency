# ASA Flight Control v0.1.1 — Confiabilidade da telemetria

13/12/2026 · [ASA-001 e tabela de sessões](../../missions/ASA-001.md) · [ASA Explorer I Rev. 01](../../vehicles/ASA-Explorer-I-01.md) · coleta original 0.1.0 · análise 0.1.1.

## Diagnóstico antes da alteração

Foram examinadas 3.605 linhas dos quatro CSVs locais, ordenando os arquivos pelo primeiro UTC. A sessão 92a5 termina em UT 6.160,91 s e 4ea5 começa em 395,88 s. A regressão é incompatível com uma única série crescente. A versão anterior encerrava record em regressão de UT, troca de cena, veículo, astro ou estágio. Não há log que identifique a ação específica na primeira quebra.

Nas demais fronteiras, o estágio muda de 2 para 1 e de 1 para 0. O código retornava antes de escrever a amostra da troca, fechava a conexão e gerava outro UUID. Os intervalos entre linhas são 0,86 e 0,78 s UT frente ao período nominal de 0,20 s real. A primeira linha de 8bc7 não traz estágio, confirmado em UT 856,84 s. A nova versão mantém a sessão e renova apenas o inventário. Pode haver atraso durante recadastro e perdas durante desconexões.

A massa vem diretamente de Vessel.mass em kg. As primeiras 7 linhas de 92a5 e 3 de 4ea5 mostram 9.000 kg, depois 2.580 kg com SolidFuel constante em 140 e empuxo zero. O coletor aceitava imediatamente o valor fornecido. A causa interna do transitório permanece desconhecida. Não há conversão de toneladas no código. O alerta de salto em solo preserva o dado. A redução posterior de cerca de 1.050 kg acompanha o esgotamento do propelente. Os streams não são atômicos. No corte ainda constam 0,724 unidades e 0,20 s depois zero.

Em 4ea5, pitch inicial de 15,40° na latitude −0,0972° e longitude −74,5577°. A projeção da vertical local no eixo X do astro dá asin(cos(lat) × cos(lon)) ≈ 15,44°. O código usava o mesmo Flight do astro para cinemática e atitude. Essa geometria explica a leitura sem exigir inclinação equivalente na plataforma. A nova atitude usa o horizonte local. O contrato instalado do kRPC 0.8.0 indica graus, kg, N e m/s no referencial selecionado. TWR usa a gravidade esférica local. A direção da velocidade não mede diretamente a atitude.

Somente a primeira linha de 8bc7 tem roll, ambas as pressões, estágio e ambas as altitudes orbitais vazios. Ela e a primeira de a5d5 têm angular_velocity vazio e ambos os mapas vazios. Os valores aparecem na segunda linha. O código iniciava a escrita assim que UT chegava, sem aguardar os demais callbacks. Esse mecanismo é compatível com as ausências, sem registro individual dos callbacks originais. Agora há espera limitada e marcação de ausências. A interpolação direta de floats na impressão explicava a precisão excessiva. A formatação fica restrita à apresentação.

## Verificação local

- Nove testes aprovados com o comando do [README](../../README.md). pip check sem conflitos. Incluem contrato instalado, referenciais, callbacks, precisão, estágio, pausa, reconexão simulada, regressão, eventos e comparação por revisão.
- O primeiro ensaio revelou incompatibilidade da seta com saída Windows CP1252 e perda da primeira velocidade positiva no detector. Correções testadas. No replay, a oscilação perto do solo exigiu limitar o rearme do detector.
- Replay dos quatro CSVs com [analisador](../../src/postflight.py). Duas cronologias de 531 e 3.074 linhas. Uma ignição, duas mudanças de estágio, corte, um ápice em UT 916,24 s coincidente com 9.325,83 m e landed em UT 999,44 s. [Estatísticas e tempos MET](../../missions/ASA-001.md). SHA-256 dos quatro originais idênticos antes e depois.
- Publicação autorizada de main e tag anotada v0.1.1. Identidade coletiva e seleção explícita. Dados brutos, HTML e binários ficam locais. A consulta remota exigiu rede fora do isolamento.

## Dependem de novo voo manual

1. Comparar massa estabilizada, empuxo, atitude e velocidades com o painel, inclusive pitch próximo de +90° na vertical. Investigar os 9.000 kg no carregamento.
2. Confirmar um UUID entre estágios, atualização de recursos e motores e retomada após perda de conexão com o mesmo veículo. Medir intervalos UTC e UT, campos ausentes e impacto em FPS.
3. Conferir eventos com o voo observado, inclusive toque e eventual ressalto. Repetir em outra revisão para comparação real. Sem inferir abertura de paraquedas apenas pelo estágio.

Monitor exclusivamente passivo. Nenhuma alteração na campanha, comando de voo, interface de controle ou algoritmo de pilotagem.
