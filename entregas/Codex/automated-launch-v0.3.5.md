# ASA Flight Control v0.3.5 · Automated Launch

[ASA-011](../../missions/ASA-011.md) · [Explorer III Rev. 01](../../vehicles/ASA-Explorer-III-01.md) · Kerbin. Ensaio offline. Campanha NO GO.

## Fluxo corrigido

O fluxo anterior exigia armar, ativar, aprovar o plano, iniciar a propulsão manualmente e autorizar cada trecho. Guidance bloqueava a plataforma por projeto. O coletor desconectava a autoridade a cada renovação de inventário e o modo por trecho encerrava na mudança de contador.

O pedido launch identifica a sessão e usa ticket, sequência e conexão exclusiva. O clique confirma o plano e autoriza uma ascensão. A validação automática reaproveita assess e verifica identificação, massa, 25 peças, dois motores, propelente, energia, atitude, SAS desligado, potência zero, alvo e rumo. A ordem de ativação é consultada diretamente antes de cada evento. A nova [sequência](../../src/automated_launch.py) é separada dos modos anteriores. A autorização só sobrevive aos vínculos esperados da mesma sessão, objeto de nave e conexão. Nenhuma consulta histórica habilita voo.

| Contador | Decisão e evidência |
|---|---|
| 5 → 4 | Acionamento do Reliant a potência zero. Após confirmação do contador e contexto válido, potência inicial e espera por empuxo e saída da plataforma. |
| 4 | PID e potência de Guidance. Sem empuxo, exigir subida, massa de 9.200 a 9.700 kg e reservas do Swivel de 360 LF e 440 Ox com tolerância de 0,5 unidade. |
| 4 → 3 | Com potência zerada observada, acionar desacoplador inferior uma vez. Confirmar novo contador e massa de 7.000 a 7.600 kg. |
| 3 → 2 | Acionar Swivel a potência zero. Confirmar contador, comandar potência e verificar empuxo antes de retomar o controle guiado. |
| Corte | Usar a projeção de apoastro existente e o limite de reserva. Exigir observação de potência e empuxo zero para registrar corte confirmado. Não acionar 1 ou 0. |

O alvo de 100 km é ASL. A antecipação e a reserva podem causar corte abaixo dele. O corte não garante órbita. Um estágio sem confirmação não é reenviado. A expiração, perda de vínculo, pausa, SAS, cancelamento ou divergência revogam a autoridade. O diário registra autorização, tentativas, envios, leituras, decisões e falhas. Cancelamento mantém o último ajuste de potência. [Procedimento e limites](../../docs/ascent-guidance.md#lançamento-automatizado).

## Verificação

- [Teste completo](../../tests/test_automated_launch.py) com relógio controlado, autoridade real, adaptador simulado e 809 amostras da bancada planar acrescidas de transições sintéticas. Uma autorização aceita, três acionamentos, dois motores, correções de atitude, redução de potência e confirmação do corte. A última amostra da trajetória de referência tinha apoastro de 99.422 m. A sequência reproduz entradas calculadas pelo simulador. Não mede a trajetória física resultante dos comandos no jogo.
- Testes negativos de pré-voo, SAS, dados antigos, perda de empuxo prematura, ordem incorreta, vínculo trocado, exclusividade, ausência de confirmação, escrita incerta e cancelamento. O teste completo detectou estado de esgotamento indevidamente herdado pelo Swivel. Corrigido na transição. Corrigida também a preparação de teste após vínculo sem primeira linha.
- Verificação passiva de amostras de plataforma da sessão 68f516c2037746c98994897098fd3043 da 0.3.4.1 e ordem de peças das inspeções locais. Sem nova sessão, sem atuação no KSP. O intervalo real para atualização de inventário e confirmação dos motores precisa de validação isolada. Mantidos limite guiado de 550 ms e watchdog de 1,6 s.
- 112 testes Python e 17 Playwright em Edge aprovados, incluindo um clique, perda de foco e cancelamento. Build TypeScript/Vite, compileall e pip check aprovados. Sem circularização, desórbita ou recuperação.
