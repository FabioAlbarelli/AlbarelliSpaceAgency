# ASA Flight Control v0.3.3 · Flight Safety & Recovery

17/12/2026 · decisão consultiva sem atuação. [Arquitetura, hipóteses e API](../../docs/flight-safety.md). O painel Voo recebe parecer, alertas com evidência e qualidade, margem, projeção vertical e estados individuais. O checklist exige planos e preserva a pilotagem manual da 0.3.0. Motor de trajetórias históricas preservado na versão de calibração 0.3.2.1. A extensão de recuperação é independente.

## Correspondência e integridade

Conferência direta dos CSVs locais, SHA-256 antes e depois. Nenhum arquivo bruto renomeado, corrigido ou publicado. Índice visível no catálogo por UUID. Relatos do comandante em 17/12 corrigem a atribuição anterior. [ASA-007](../../missions/ASA-007.md) solo sem UUID próprio comprovado. [ASA-008](../../missions/ASA-008.md) guiada com acionamentos acidentais. A proposta antiga a 80% não comprova a execução daquele plano.

| Rótulo · sessão | Linhas | Atribuição | SHA-256 |
|---|---:|---|---|
| ASA-007 · 687d7a87ead3431f80d8239d09f29efd | 10.731 | ASA-008 guiada, dia 14 | 060bb4c325d78be34c7d04d883cad6ac8009d910290027c600c136fac8e0422f |
| ASA-009 · 359a449655dc4032b48e6dd46152c307 | 4.194 | Plataforma em 15/12, MET zero | 829cc3981ac877815d92a51d8fdf9077dcaf0d0774e13b67b1d6b633ce1b5d2f |
| ASA-009 · b6e0264042d34bbbb2c5174afe1c97e7 | 7.148 | Voo de 16/12 | dcccb857403638c90c85b5c87e90319c5e63c1a4cd7bb298ec8e963cda37a257 |
| ASA-009 · 95cb4e3a7175416eafe2b61ef7e0bde5 | 540 | Plataforma após acidente, MET zero, massa inicial anômala de 13.000 kg | 8a868944ff091985ed0da462e8a67746b0f7a66b894b9bae41eb9c4983e4981b |
| ASA-0010 · fd182f6a5d294a4fb55b2c4e162d58bb | 4.299 | ASA-010 em 17/12, 1.312 linhas de plataforma seguidas de voo e solo | 7d8efe154e0190f71dc603ffb964c825759a268d34b8ea4e39acbb00743f6e8d |

A sessão com zero extra começou em pré-lançamento, chegou a MET 624,71 s e contém o pouso. Não foi encontrada outra sessão rotulada ASA-010. Um horário de confirmação visual pode suceder a primeira transição registrada. As fichas confrontam cada observação com a amostra mais próxima.

## Reprodução offline · Explorer IIb Rev. 01 em Kerbin

[ASA-009](../../missions/ASA-009.md) · Primeiro WARNING por descida com dispositivo recolhido em MET 105,28 s. O aviso antecede o início inferido da separação e pede conferência. A abertura nunca é recomendada apenas pela velocidade. CRITICAL em 230,68 s a 1.772,45 m AGL, velocidade vertical −216,55 m/s, distância de frenagem com reação de 1.804,02 m e saldo de −31,57 m. Antecedência de 7,18 s sobre a primeira abertura parcial e 8,62 s sobre a última leitura. Projeção com arrasto de 8,24 s e balística de 7,06 s. Abertura parcial em 237,86 s, FAILED em 239,30 s. Acidente e reversão confirmados pelo comandante, responsabilidade compartilhada com a coordenação. O recuo de UT entre sessões é compatível com o relato. Não há comprovação de que intervenção no alerta evitaria o acidente.

[ASA-010](../../missions/ASA-010.md) · WARNING em 105,32 s enquanto recolhido. Separação inferida por massa e estágio em 112,88 s com estado momentaneamente ausente. SEPARATED em 113,08 s. ARMED em 117,28 s, SEMI_DEPLOYED em 173,74 s, FULLY_DEPLOYED em 237,88 s e LANDED em 488,23 s. Sem CRITICAL. Recuperação de Jeb e saldos são confirmação humana.

A previsão mantém a configuração observada. Na transição para deployed ainda havia −146,29 m/s. O modelo com área plena imediata estimou 338,40 s restantes contra 250,35 s registrados, erro de +88,05 s. Após estabilização perto de MET 250 s, estimou 242,41 s e 5,33 m/s, ante cerca de 238,23 s e 5,43 m/s verticais antes do contato. O aviso de desaceleração permanece acima de 12 m/s. Hipóteses exploratórias avaliadas no mesmo histórico, sem validação independente. Ajuste de inflação e medição de desempenho real pendentes.

## Validação e exceções

- 80 testes Python aprovados com unittest discover -s tests, incluindo os replays integrais de 11.447 linhas em tests/test_safety.py. Sem os arquivos privados os dois casos são ignorados. Também cobertos queda sem arrasto, perfil, massa, campos ausentes, atraso, pausa, reconexão, falha térmica, regressão e múltiplos dispositivos.
- compileall e pip check sem erros. npm run build com TypeScript e Vite aprovado. 12 testes Playwright em Edge aprovados em duas rodadas completas com servidor e navegador no mesmo ambiente. Cobertura inclui checklist, alerta persistente, 390 px, histórico, simulação e autoridade simulada. Sem teste acústico físico. Avisos de depreciação do Node e de cores do terminal.
- A expectativa inicial de crítico antes de MET 230 s falhou por 0,68 s. Sem alterar a equação para ajustar o resultado, passou-se a verificar mais de 6 s entre crítico e abertura observada. Critério retrospectivo de regressão, sem valor de certificação.
- O sandbox impediu a inicialização do Edge e depois o acesso à porta isolada. Foi preciso encerrar apenas o processo de teste inacessível. Em contexto comum houve inicialização com --no-browser, uso do painel e término cooperativo por --stop sem resíduo de instância. Scripts de inicialização e parada preservados.
- Nenhuma conexão de voo solicitada ao KSP, nenhuma atuação ou modificação da campanha. Leitura kRPC 0.8.0 conferida no cliente instalado. Pendentes disponibilidade real, mods, carga, atraso de streams, resposta sonora e validação prospectiva do envelope. [ASA-011](../../missions/plans/ASA-011.md) é proposta em NO GO. Nenhuma versão seguinte iniciada.
