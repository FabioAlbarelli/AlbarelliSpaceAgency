# ASA Explorer III · Rev. 01

**Nome no editor**

    ASA Explorer III

**Descrição proposta para o editor**

    Albarelli Space Agency · ASA Explorer III · Rev. 01 · ASA-011. Protótipo experimental tripulado, primeiro candidato orbital da ASA. Objetivo de órbita circular equatorial de 100 km em Kerbin, rumo leste, ciência e retorno. Propulsão líquida em dois estágios, LV-T30 Reliant e LV-T45 Swivel. Controle manual, ASA consultiva. Recuperação prevista com escudo de 1,25 m e Mk16. Em reavaliação após ensaios suborbitais, NO GO.

A descrição acima é documental. O arquivo de montagem permanece intacto. A revisão consta no CSV. A condição tripulada é de projeto.

## Configuração conferida em 18/12/2026

O arquivo de montagem e o registro salvo em PRELAUNCH identificam 25 peças. Os vínculos no arquivo de montagem permitem separar os dois conjuntos de tanques.

| Evento de ativação | Peça | Evidência de projeto |
|---|---|---|
| 4 | LV-T30 Reliant | 100%, seis FL-T200, quatro Basic Fin, sem gimbal |
| 3 | TD-12 | Descarte previsto do conjunto inferior |
| 2 | LV-T45 Swivel | 100%, quatro FL-T200, ModuleGimbal |
| 1 | TD-12 | Separação prevista da cápsula com escudo |
| 0 | Mk16 | 0,04 atm, 1.000 m no arquivo de montagem e 2.000 m AGL na plataforma |

Também constam Mk1 Command Pod, HeatShield1 de 1,25 m com 200 unidades de Ablator, termômetro, dois experimentos Goo e antena longAntenna. O contador 5 do pré-lançamento precede a primeira ativação prevista. Nenhuma ativação observada no CSV de 18/12.

Massa de 15.470 kg, 900 unidades de LiquidFuel, 1.100 de Oxidizer, 10 de MonoPropellant e carga inicial de 50 EC. Estoque líquido nominal para os motores de 10.000 kg. TWR inicial teórico a 1 atm de 1,352. Δv ideal no vácuo de 3.937,52 m/s. Custo de 9.707 fundos informado pelo comandante, sem auditoria de transação. A diferença do ajuste do Mk16 exige nova conferência quando a montagem for recarregada.

[Missão](../missions/ASA-011.md) · [Plano](../missions/plans/ASA-011.md) · [Cálculos](../docs/orbital-readiness.md)

## 19/12/2026 · configuração observada em voo

As [dez inspeções da 0.3.3.1](../entregas/Codex/ascent-guidance-v0.3.4.md) confirmam Mk16 ajustado a 2.000 m e, na pilha completa, 25 peças e ambos os limitadores a 100%. Em f6beba3b a massa caiu cerca de 2.080 kg após contador 3. O contador 2 mostrou 13 peças com Swivel e o 1 seis sem motor, massa final de 1.344,49 kg. A rotação excedeu 0,90 rad/s antes do empuxo superior. A estabilidade após separação e a margem elétrica exigem revisão. Nenhuma mudança construtiva nesta entrega. A [orientação 0.3.4](../docs/ascent-guidance.md) foi avaliada offline. Recuperação pendente.

## 20/12/2026 · ASA-011 · 0.3.4.1

Explorer III Rev. 01, estágio 5 na plataforma. As devoluções da autoridade foram investigadas no software, sem mudança de peças, revisão ou descrição. Validação física pendente. [Relatório](../entregas/Codex/control-authority-v0.3.4.1.md).

## ASA-011 · 0.3.4.2 · Background Guidance

Explorer III Rev. 01 permanece sem alterações construtivas. A orientação depende de trecho propulsivo autorizado. Disponibilidade e resposta física do SAS para cancelamento local ainda precisam de validação no KSP. [Relatório](../entregas/Codex/background-guidance-v0.3.4.2.md).

## ASA-011 · 0.3.5

A Rev. 01 é a referência da automação de ascensão. Nenhuma mudança de peças ou do arquivo de montagem. Controle experimental até o corte. A descrição de controle manual acima registra o projeto anterior. [Relatório](../entregas/Codex/automated-launch-v0.3.5.md).
