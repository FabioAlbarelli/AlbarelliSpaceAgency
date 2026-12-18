# ASA Flight Control v0.3.3.1 · Orbital Readiness

18/12/2026 · origem v0.3.3, commit 342350e. [ASA-011](../../missions/ASA-011.md) em pré-lançamento com [ASA Explorer III Rev. 01](../../vehicles/ASA-Explorer-III-01.md). **NO GO**. Sem comandos ao jogo, lançamento, edição de campanha, PID ou início da versão seguinte.

## Investigação da inspeção

O comandante observou InvalidOperationException em pausa e em execução, com e sem perfil detalhado. A coleta seguia ativa. O KSP já estava fechado durante a investigação. KSP.log e Player.log não continham a pilha dessa exceção. A versão anterior conservava somente o nome da classe na mensagem de falha. O mecanismo abaixo é verificável na versão instalada. A ordem exata das exceções da ocorrência original permanece sem registro.

1. A montagem usa um LV-T30 sem ModuleGimbal e um LV-T45 com esse módulo. Em 342350e, src/vehicle.py consultava Engine.gimballed, Engine.gimbal_limit e Engine.gimbal_locked para cada motor antes de gerar o perfil do corpo.
2. A inspeção estática dos metadados e instruções da DLL KRPC.SpaceCenter 0.8.0 confirma que get_GimbalLimit e get_GimbalLocked chamam CheckGimballed. Sem módulo, essa guarda lança System.InvalidOperationException com a mensagem “Engine is not gimballed”. Logo, gimbal_limit é a primeira dessas chamadas incompatíveis no Reliant. O hash SHA-256 do módulo instalado coincide com a cópia local da distribuição, 5162b2e7082d89dffef4bc22826abd22984a3d982e28e21ed9c1caf7465d0ebc.
3. No cliente Python 0.8.0 a classe deriva de RuntimeError e pode ser gerada por conexão. O leitor tratava RemoteError e alguns erros nativos, deixando essa exceção escapar. A consulta inteira terminava antes do arquivo. Outros membros condicionais também podem falhar, inclusive informações de Δv indisponíveis para um estágio.
4. A rota consultava sempre o arquivo mais recente do diretório. O último registro da ASA-0010, correspondente à ASA-010, era do Explorer IIb com 1.050 kg após separação. Essa leitura não descreve o Explorer III.

**Correções** · Limite e trava exigem gimbal confirmado. A [inspeção](../../docs/vehicle-intelligence.md) isola falhas de propriedades opcionais, conserva valores indisponíveis e identifica componente, chamada, classe e mensagem filtrada. Os erros parciais acompanham o arquivo local. Falhas fatais de vínculo, transporte ou gravação não produzem uma nova leitura válida. O backend mantém o resultado do vínculo em memória, invalida-o ao trocar ou repetir a consulta e separa o histórico. O navegador verifica sessão e estágio, inclusive no início em pausa. A seleção de perfis de simulação indica a origem histórica.

## Evidência de solo

Sessão fc2ffcda1a7e4d0687279a742d3fc6f6 da 0.3.3. SHA-256 do CSV antes e depois e75717353541a56d9fa82a0239fdd14b8f2d8e60bfd3e470679cb19b3efbb400. As 7.027 linhas permanecem em pre_launch, MET zero, massa de 15.470 kg, estágio 5 e empuxo zero. Os dois canais de motores, estoques líquidos, 200 unidades de Ablator, um paraquedas recolhido e carga elétrica inicial de 50 foram conferidos diretamente. A primeira validação de solo de NORMAL, RECOVERY_READY, checklist, reconhecimento do escudo e atualização do Mk16 foi relatada pelo comandante. Não existe inspeção arquivada do III que confirme esses indicadores.

A montagem local, SHA-256 1bf1c3c401e008b904f19412a816f4fdb3588e99363bfb74e3486fd034080083, e o registro salvo em pré-lançamento confirmam as 25 peças e os dois limitadores a 100%. O Mk16 tem pressão mínima próxima de 0,04 atm em ambas as fontes. A montagem mantém 1.000 m e o módulo da nave salva confirma 2.000 m. Não presumir que o ajuste da plataforma se repete ao recarregar o projeto. O custo de 9.707 fundos é relato. Nenhum arquivo bruto de voo, campanha, montagem, log ou binário faz parte da publicação.

## Engenharia

A [preparação orbital](../../docs/orbital-readiness.md) calcula separadamente consumo, descarte, troca de propulsor, efeitos de pressão constante e reserva hipotética de retorno. Os resultados reproduzem por arredondamento os valores informados de 1.492 e 2.446 m/s, 3.938 m/s no vácuo e TWR inicial de 1,35. O exemplo de órbita circular a 100 km com periastro de retorno a 30 km pede 59,91 m/s impulsivos, cerca de 65,34 kg sem contingências. Esse valor não define um retorno seguro. A trajetória propulsada integrada continua limitada a um motor. Não há cálculo validado de curva gravitacional, inserção, reignição ou reentrada térmica.

## Verificação e pendências

- Python 3 · 88 testes aprovados em unittest discover -s tests, incluindo histórico privado da ASA-011 e replays anteriores. compileall e pip check sem erros. A primeira injeção de falha térmica retornou somente o índice da peça. A ordem de leitura foi corrigida para obter o nome antes da temperatura e o teste passou.
- Testes sintéticos com dois motores, dois grupos de separação, escudo, falha de sensor e Δv parcial, exceção dinâmica, transporte interrompido, troca de vínculo e histórico antigo. O teste impede até a tentativa de leitura de gimbal no motor fixo.
- TypeScript e Vite aprovados, pacote npm 0.3.3-1. Playwright em Edge com 15 testes aprovados, inclusive pausa inicial, descarte de histórico incompatível, orçamento, reserva e largura de 390 px. Servidor temporário em porta isolada, encerrado ao final. A instância ASA preexistente não foi reiniciada. Avisos de depreciação do Node e configuração de cores não interromperam os testes.
- Pendente validar no KSP a inspeção real do Explorer III em pausa e em execução, com perfil padrão e detalhado. Também pendem margens de controle, consumo e estabilidade, sequência de estágios, circularização, reserva, proteção térmica e aprovação de trajetória e recuperação. [Planejamento atualizado](../../missions/plans/ASA-011.md).
