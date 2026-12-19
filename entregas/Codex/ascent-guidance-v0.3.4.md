# ASA Flight Control v0.3.4 — Ascent Guidance

19/12/2026 · base v0.3.3.1 a32e41a · [ASA-011](../../missions/ASA-011.md) · [Explorer III Rev. 01](../../vehicles/ASA-Explorer-III-01.md) · [controle, parâmetros e procedimentos](../../docs/ascent-guidance.md)

**NO GO.** Três tentativas com ativação de estágio. Na mais longa houve inversão de rumo, forte excesso de apoastro e esgotamento de propelente e energia. O periastro final negativo exclui órbita estável. O comandante relata retorno da campanha à plataforma após queda de energia do computador. A missão continua aberta, sem recuperação confirmada. Esta entrega não executou comandos reais nem modificou a campanha.

## Integridade e cronologia

Seis CSVs locais, 24.431 amostras. Leitura estrita de colunas, JSON, valores numéricos relevantes, sessão e missão. Terminadores finais presentes, sem bytes nulos, UTC e UT crescentes dentro de cada série, sem regressão interna de MET. Em C uma amostra de estágio 1 assinala ausência do canal de paraquedas e três recursos. Integridade estrutural não exclui perda de amostras ainda em memória no desligamento. Nenhuma entrada de comando manual localizada para a missão. A autoria das entradas de controle fica indeterminada.

| Série e UUID | Data UTC | Início–fim UTC | UT inicial–final (s) | MET final (s) | Linhas | Contadores |
|---|---|---|---|---:|---:|---|
| Solo fc2ffcda1a7e4d0687279a742d3fc6f6 | 18/12 | 09:18:13.053–09:48:40.851 | 11013,87–12419,45 | 0 | 7027 | 5 |
| A 7dc5f2ab60234fab88a8b3fbc8d7d2b9 | 19/12 | 08:31:54.835–09:19:46.352 | 12438,07–15306,99 | 58,54 | 14345 | 5→4 |
| B 1b9c2cf2044d4a38891a22ee4ff5c9a8 | 19/12 | 09:20:01.194–09:20:35.542 | 15244,77–15279,05 | 11,58 | 173 | 5→4 |
| C f6beba3b47e949fc9e5104a39dc00c43 | 19/12 | 09:20:45.531–09:49:54.480 | 15244,79–15554,07 | 291,98 | 1534 | 5→4→3→2→1 |
| Solo D 16aba6a03e8e4570991c1dc8912c0ba0 | 19/12 | 09:54:23.248–09:55:02.101 | 15244,23–15283,23 | 0 | 193 | 5 |
| Solo E ee144d043b17433abee698b36451bd78 | 19/12 | 09:55:10.032–09:59:02.004 | 15291,07–15523,09 | 0 | 1159 | 5 |

O primeiro arquivo pertence à 0.3.3 e os demais à 0.3.3.1. Retrocessos de UT nas fronteiras A→B, B→C e C→D de 62,22, 34,26 e 309,84 s. Cada UUID foi analisado isoladamente. B, C e D mostram massa transitória de 23.000 antes de 15.470 kg. D e E registram EC zero. A sequência não data o desligamento físico nem prova o mecanismo de cada retorno.

Lacunas com ΔUTC acima de 2 s ou ΔUT acima de 0,5 s, em segundos. No solo de 18/12, a partir de 09:37:12.252 e 09:37:24.451, pares ΔUTC/ΔUT de 6,810/0,94 e 415,805/0,10. Em A houve ΔUT de 0,98 junto de 08:32:02.831. Em C ocorreram os intervalos abaixo, compatíveis com pausas ou interrupções de coleta. O tempo de parede não serve como duração de queima.

| MET anterior | ΔUTC | ΔUT |
|---:|---:|---:|
| 52,84 | 18,613 | 0,70 |
| 53,86 | 3,206 | 0,62 |
| 57,42 | 135,004 | 0,88 |
| 76,78 | 324,601 | 1,02 |
| 123,02 | 662,605 | 1,12 |
| 282,66 | 299,005 | 0,42 |

Dez inspeções locais de esquema 1 sem falhas registradas, por prefixo e contador. A tem bd79a72a (5) e 799de549 (4). B tem 4ec0266d (5) e 34a3852e (4). C tem 4ef0b0fc (5), dceb6b5e (4), 65f7e9b9 (2) e a0636cb5 (1). D e E têm 04c18db8 e 53c046b9 (5). A primeira de A começa e termina em UT 12437,19, compatível com tempo parado. Nos contadores 5 e 4 há 25 peças, Reliant fixo e Swivel com gimbal a 100%. Em 2 há 13 peças com Swivel e em 1 há seis sem motor. Mk16 em 2.000 m. Sem inspeção de contador 3. Evidência de inspeção bem-sucedida na 0.3.3.1.

## Tentativas e investigação

**A.** EC de 46,33 até o primeiro zero às 09:07:16.952 ainda no solo. Ativação 5→4 às 09:18:47.610, UT 15248,41, MET zero, 1,31 EC, depois 50 EC. Em MET 19,94 pitch de 61,5°, velocidades horizontal/vertical de 44,6/78,7 m/s frente a 84° e 7,3/86,1 em C aos 19,90 s. Inclinação precoce. Pico de empuxo 217,30 kN e altitude máxima 2.790,14 m aos 47,74 s. Termina a 2.211,30 m, pitch −11,54°, velocidades 546,09/−111,53 m/s, q 136,18 kPa, massa 10.840,62 kg e Ap/Pe de cerca de 2.913/−572.018 m.

**B.** Ativação 5→4 às 09:20:20.975 em MET zero, empuxo a partir de 09:20:23.943. Fim a 331,22 m, pitch 67,5°, velocidades 19,26/43,52 m/s, q 1,25 kPa, 14.547,91 kg, empuxo 206,78 kN e Ap/Pe 421,51/−598.241,87 m. Sem evidência do destino após esse ponto.

**C.** Eventos observados com MET em segundos, velocidades de superfície em m/s e altitudes ASL em metros.

| MET | Observação |
|---:|---|
| 0–0,08 | 5→4 às 09:21:02.715, UT 15262,01, 0,239 EC. Empuxo chega a 205,51 kN. |
| 60,28–76,08 | Max Q 30.376,47 Pa. Empuxo 237,41 kN aos 75,88 s e zero aos 76,08. Massa 9.470,12 kg, LF/Ox 360,01/440,01. Consumo inferior de aproximadamente 6.000 kg. |
| 77,98–78,18 | 4→3 às 09:30:19.315, UT 15340,09. Altitude 15.292,53, pitch/heading/roll 38,97°/90,86°/81,6°, horizontal/vertical 501,45/389,35, q 20,56 kPa, rotação próxima de 0,01 rad/s. Queda de 2.080 kg para cerca de 7.390 kg. |
| 80,38–82 | 3→2 às 09:30:21.717, UT 15342,49. Pitch 57,18°, q 16,25 kPa e empuxo zero. Pitch passa por 87,2°. Heading e roll de Euler mal condicionados perto da vertical. |
| 83,38–85,40 | Rotação 0,9035 rad/s, pitch 30,67°, heading 280,99°, q 11,87 kPa antes do empuxo. Aos 83,58 s surgem 213,01 kN rumo a oeste. Aos 85,40 s empuxo zero, pitch −5,14°, heading 278,45°, velocidades 421,62/319,62 e cerca de 3.878 kg de propelente. |
| 90–120 | Pitch −42,1° aos 90 s. Novo empuxo aos 102 s com velocidades 390/151. Rotação de 1,0496 rad/s aos 108 s. Aos 120 s heading 90,3°, pitch 24,96°, velocidades 780,5/299,9. |
| 145,14–156,32 | Ap 101.454 e Pe −318.883 ao cruzar a meta de apoastro. Vertical de 746,44 aos 150,12 s. Empuxo zero aos 156,32 com Ap 339.136,62 e somente 157,84 kg de propelente. |
| 159,14–164,12 | Nova queima até cerca de 163,72 s. Ap máximo 504.066,95, Pe −25.483,73 e horizontal 2.325,42. Propelente esgotado aos 164,12 s. |
| 240,64–243,46 | EC 49,88 → 37,88 → 25,88 → 13,88 → 1,88 → 0, com leituras intermediárias em 240,86, 241,66, 242,26 e 242,86. Zero às 09:44:07.280. |
| 283,48 | 2→1 às 09:49:45.892, UT 15545,59. Massa de 3.384,49 para 1.344,49 kg. |
| 291,98 | Suborbital, estágio 1, altitude 131.473,91, Ap 498.818,10, Pe −24.712,13, horizontal 2.019,44, vertical 672,62, EC zero, massa 1.344,49 kg. |

A divergência angular já existia antes do empuxo do Swivel. A mudança de inércia e perda das aletas sob q ainda alto, o intervalo sem empuxo e a resposta dos controles são hipóteses concorrentes. SAS aparece ligado e o canal combinado de pitch chega ao limite em módulo. Os dados não isolam torque aerodinâmico, comando do jogador, SAS ou efeito da separação. O rumo oeste persiste fora da vertical e a velocidade horizontal cai. Prioridades de ensaio são modular q, verificar amortecimento antes da retomada, preservar velocidade para leste e antecipar a redução de potência pelo crescimento do apoastro. Aumentar apenas o apoastro consumiu margem necessária à circularização e ao retorno.

O comandante situa o esgotamento de EC de C após tentar transmitir um experimento científico. A série mede a descarga, sem identificar o consumidor ou comprovar falha de software. O zero anterior de A é ocorrência distinta. A velocidade da descarga em C limita a utilidade de alertas reativos.

## Validação offline

**Replay observador.** Em C a lógica propôs KICK aos 14,50 s, TURN aos 40,90, TRANSITION aos 76,08, SECOND aos 80,38 pelo contador, APPROACH aos 142,34 e CUTOFF aos 144,54 com Ap 95.962 m, projeção 101.085,56 m e Δv ideal de cerca de 789 m/s. SAS bloqueava atuação. As amostras seguintes são do voo registrado. O replay não estima o resultado físico de um corte alternativo.

**Malha fechada simulada.** O módulo tools.ascent_sim integra translação em plano equatorial, arrasto simplificado, massa variável e resposta angular amortecida a cada 0,2 s. A bancada impõe troca instantânea com perturbação de 0,03 rad/s. Sem atraso humano, SAS, flexão, modelo elétrico dinâmico ou torques completos nos três eixos. O primeiro ajuste com rampa de 160 m/s e desvio 4° subiu quase vertical e saiu do envelope aos 249,6 s. A revisão corrigiu a representação do módulo horizontal e adotou rampa de 85 m/s e 7°. Em varredura com 9° e início a 60 m/s houve saída por q de cerca de 51 kPa aos 112 s. A sensibilidade exige calibração no jogo.

| CdA (m²) | Resposta relativa | MET de proposta de corte | Ap (m) | Pe (m) | Δv ideal restante (m/s) | q máximo (Pa) | Erro máximo (°) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,45 | 1,00 | 161,6 | 99422 | −13622 | 674 | 22480 | 2,08 |
| 0,65 | 0,75 | 164,8 | 99393 | −6977 | 614 | 21246 | 2,33 |
| 0,30 | 1,25 | 159,0 | 99305 | −23852 | 724 | 23270 | 1,88 |

Todos os periastros permaneceram negativos. Margem bruta acima de 200 m/s antes de circularizar não certifica desórbita ou recuperação.

**Regressão aprovada.** compileall de src, tests e tools, pip check, 99 testes Python por unittest discover, build TypeScript/Vite e 16 testes Playwright no Edge. Cobertura de base vetorial, sinais, amortecimento, limites, energia, estágio, autorização, exclusividade, SAS, pausa, dados antigos, desconexão, watchdog, cancelamento e corte em adaptador simulado. Interface testada com dados controlados. Avisos de ambiente Node e cores sem falha de execução.

**Pendente no KSP.** Conferência passiva de sinais, referências, cadência e consumo. Sob autorização futura em ensaio isolado, resposta real de cada eixo, saturação, transferência manual, estabilidade pós-separação, custo do intervalo sem atuação, latência do corte e comportamento do kRPC sob interrupção. Permanecem abertas circularização manual, reserva efetiva, reentrada térmica e recuperação. Sem validação em voo da 0.3.4.

## SHA-256 dos originais locais

Valores reconferidos após os testes. Dados brutos fora do repositório.

```
fc2ffcda e75717353541a56d9fa82a0239fdd14b8f2d8e60bfd3e470679cb19b3efbb400
7dc5f2ab 37140ee793f2997dbbd78022cd1e72fa7b61a1b6945cdc40863425c1611fc949
1b9c2cf2 4b736ec413e4c12b881d749d681d5451c930f1db80df71f5f2fe2d54d0246bf9
f6beba3b 71f8427af37ba5d50b65a9715e29c1e9acafa948fc1fa5d0ff5ab5f96dbe66ab
16aba6a0 41b0d97f4d79278622dff6436f30ac1f442e525c2ca228c89720bbc13f00f57a
ee144d04 78e69f98fd97714542d25adedcfad60664048987dcc863ea4027e80b2b670496
```
