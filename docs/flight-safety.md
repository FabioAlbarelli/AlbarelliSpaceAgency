# Segurança e recuperação · 0.3.3

## Contrato e evidência

O coletor acompanha as transições por amostra. SafetyManager guarda apenas a última linha e a inferência de separação. Uma queda de massa superior a 10% junto à redução de estágio em voo é indício, sujeito a transientes. Mudança de sessão ou regressão zera essa inferência. A gravação fecha o segmento em regressão de UT ou MET e conserva o arquivo. Pausa confirmada suspende o parecer. Conexão interrompida, ausência de progresso por mais de 2 s e perda do WebSocket suspendem a apresentação de estimativas. A idade individual de callback continua em stale. Estágio e massa constantes são possíveis. Altitude sem renovação em descida ou velocidades vertical e total simultaneamente antigas invalidam a previsão. Não há diagnóstico inequívoco de sensor travado.

src/safety_reader.py executa leituras em segundo plano no vínculo do coletor. Reutiliza a ordem dos objetos dos streams de paraquedas, troca a geração no novo vínculo e descarta amostras com 2 s ou mais ou de estágio e sessão diferentes. Atualiza após intervalos de 0,5 s mais a duração das consultas. Uma peça por ciclo, com retenção dos alertas térmicos até a próxima leitura da peça. A idade indicada é interna ao ciclo de varredura. Uma interrupção do leitor pode deixar os dados opcionais ausentes até novo vínculo. Sem RPC adicional no caminho de escrita. O transporte é compartilhado e falta medir contenção real.

src/safety.py calcula o parecer sobre uma cópia lógica da última linha fora do bloqueio de gravação, a pedido do painel. O contrato safety em /api/live inclui channels, charge, info, devices, estimate, state, level, separated, checks e alerts conforme disponibilidade. Os alertas trazem causa, evidência, gravidade, qualidade e recomendação. Ordem de prioridade CRITICAL, WARNING, CAUTION, UNKNOWN e NORMAL. NORMAL indica ausência de alertas detectados nos dados disponíveis. O sistema não certifica a sobrevivência. Sem autorização, comandos, veto ou acesso a Authority. O CSV e as inspeções continuam com o esquema anterior. Os dados adicionais ao vivo são voláteis.

## kRPC 0.8.0

Conferência estática no cliente Python instalado, krpc.ksp.spacecenter. Sem validação no servidor do jogo nesta entrega.

| Fonte | Uso e limites |
|---|---|
| Parachute.part e Part.stage | Peça e estágio de ativação. Tipo principal ou auxiliar por nome conhecido ou drogue, heurística sujeita a localização e mods. Índices locais ao inventário. |
| Parachute.state | stowed, armed, semi_deployed, deployed ou cut. A indicação parcial é específica do sistema padrão. |
| Parachute.deploy_min_pressure e deploy_altitude | Ajustes stock em atm e metros. Comparação com pressão estática em Pa por 101.325 Pa/atm e AGL local. Atingir ambos não comprova abertura. |
| Parachute.safe_state | safe, risky, unsafe ou none. O jogo combina velocidade do ar, pressão e temperatura. Pode indicar unsafe no primeiro segundo de carregamento. none pode ocorrer fora da atmosfera ou após abertura ou corte. Não se reconstrói Safe nos CSVs antigos. |
| Part.modules | ModuleAblator sugere proteção ablativa. Pernas, rodas e motores são candidatos a meios alternativos. Sem prova de capacidade de pouso ou cobertura de módulos de terceiros. |
| Part.temperature, skin_temperature e limites | Kelvin. Aviso a 90% e crítico no limite. Amostragem rotativa pode perder transientes. |
| Vessel.velocity e direction | Ângulo em radianos entre o eixo frontal e o negativo da velocidade no mesmo referencial rotativo do corpo. Indefinido até 1 m/s. Desvio maior que 1,57 rad é indicativo na descida. |
| Control.state, Comms.can_communicate, Engine.max_thrust e recursos | Controle pleno, comunicação, motor com empuxo máximo positivo e energia disponível. Não asseguram alimentação, alcance ou comando bem-sucedido. |

## Recuperação e previsão

src/recovery.py reavalia o estado por evidência atual. LANDED e SPLASHED prevalecem sobre corte no solo. Em voo, massa zero ou todos cortados indicam FAILED. A ausência de inventário ou de estado individual produz UNKNOWN. FULLY_DEPLOYED exige todos abertos. SEMI_DEPLOYED cobre abertura parcial ou conjunto parcialmente aberto. ARMED requer evidência de armamento. SEPARATED é inferência. RECOVERY_READY exige indicação safe de todos os recolhidos, RECOVERY_NOT_READY indica risco explícito. Os estados individuais permanecem visíveis mesmo em grupos mistos. Um estágio isolado nunca comprova abertura.

Deslocamento vertical descendente positivo v em m/s. Enquanto a abertura completa não está confirmada, a reserva experimental é AGL − (v × 4 s + v² / (2 × 25 m/s²)). Representa atraso hipotético a velocidade constante e frenagem líquida constante. Não representa distância certificada do Mk16. AGL abaixo de 500 m ou reserva não positiva em descida sem abertura completa gera CRITICAL. Abaixo de 2.000 m ou com reserva inferior a 1.000 m gera WARNING. Em abertura completa acima de 12 m/s verticais há cautela, crítica abaixo de 100 m. Referências experimentais, assim como q de 100 kPa. A pressão dinâmica, Mach, atitudes, velocidades, ASL e AGL acompanham o parecer e os instrumentos. Não há curva estrutural por Mach validada.

A estimativa balística resolve h = vt + gt²/2, sem ar. A integração vertical resolve dv/dt = g − ρ CdA v²/(2m) por arrasto implícito e deslocamento trapezoidal, passo padrão de 0,25 s, até 6.000 passos. Interpola o último passo. Aceita profile validado em nós ASL, densidade e pressão do motor de dinâmica, com interpolação logarítmica quando cobre a descida. Ao vivo usa densidade local e perfil exponencial aproximado em Kerbin com escala de 6.000 m e gravidade de superfície, padrão 9,81 m/s². Outros corpos precisam de parâmetros próprios. Sem suporte suficiente fica apenas a balística ou N/D.

Massa e configuração são reavaliadas a cada amostra. Para Explorer IIb Rev. 01 em Kerbin com 1.050 kg, CdA hipotético de 0,45 m² antes da abertura, 1,1 m² parcial e 600 m² completo. Hipóteses exploratórias da ordem de mg/q em descida estabilizada, sem ajuste independente. Parâmetros cda, gravity, scale, profile, delay, deceleration e step ajustáveis na função. Terreno fixo, sem previsão lateral, vento, queima futura, separação futura ou dinâmica de inflação. A transição imediata de CdA superestima a frenagem inicial. Ver [resíduos](../entregas/Codex/flight-safety-recovery-v0.3.3.md).

## Interface

Voo exibe parecer durante coleta ativa. Destaques são opcionais, com crítico sempre evidente. Som local opcional para WARNING e CRITICAL na aba Voo, por mudança de alerta prioritário e com intervalo mínimo de 30 s para a mesma causa e nível enquanto montada. Histórico sem aconselhamento ao vivo. Reprodução de segurança via testes offline.

No pré-lançamento o painel combina os checks do backend e as confirmações locais do comandante para identificação completa, propelentes, estágios e planos de trajetória e recuperação. UNKNOWN em item essencial mantém NO GO. GO exige todos positivos e nível NORMAL. A avaliação é conservadora e exige paraquedas configurados mesmo em projetos de recuperação alternativa ainda não qualificados. Confirmações são descartadas ao desmontar a seção, sair da fase ou perder os dados. O parecer não executa nem impede comandos manuais.
