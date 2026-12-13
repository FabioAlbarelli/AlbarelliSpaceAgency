# ASA Flight Control v0.2.0 — Mission Control

13/12/2026 · base 0.1.1 sincronizada até 19f066a · [guia](../../docs/mission-control.md) · [telemetria](../../docs/telemetria.md).

## Entrega

Quatro telas PySide6 com leitura ao vivo, gráficos e horizonte, cadastro local por revisão, fichas, relatórios, replay, comparação por MET e consulta pontual de contratos. O coletor compartilhado notifica a interface após gravação e preserva o terminal com --cli. A janela começa offline. A bandeira oficial foi conferida byte a byte após decodificação Base64, sem metadados adicionais no PNG. Sem atuação, mudança de campanha ou controlador PID.

## Evidências

- [ASA-002](../../missions/ASA-002.md) · [ASA Explorer II Rev. 01](../../vehicles/ASA-Explorer-II-01.md) · sessão 77159224981e4c828b523f1107c96e93 capturada em 0.1.1. Leitura direta de 984 linhas. 4.985,69 m ASL, 304,03 m/s, dois períodos de empuxo, três transições de estágio sem quebra de sessão. Três ausências parciais de inventário. Os alertas de massa funcionaram. Os degraus de carga após o pouso motivaram um filtro de revisão. Resultados econômicos e recuperação são confirmações externas. Relatório HTML gerado somente em telemetry.
- [ASA-001 e UUIDs](../../missions/ASA-001.md) · Explorer I Rev. 01 · quatro CSVs 0.1.0. A comparação inicial selecionou apenas um pré-lançamento. O catálogo passou a oferecer também o grupo contínuo de 3.074 amostras com três intervalos acima de 0,5 s UT. Mantém separado o trecho de 531 linhas. A atitude legada não é local.
- Cinco SHA-256 dos CSVs idênticos antes e depois. Dados brutos, prévias gráficas, fichas locais e HTML fora da seleção Git. Publicação de main e tag anotada v0.2.0 autorizada para esta entrega.

## Validação local

Python 3.13.17, PySide6 6.9.3, kRPC 0.8.0 e protobuf 7.37.0. Instalar.bat, pip check e Iniciar.bat --cli --help verificados, inclusive de outro diretório. Instalação exigiu acesso de rede externo ao isolamento. A saída de análise com setas exigiu UTF-8. Os dois modos do inicializador usam -X utf8.

17 testes aprovados com o comando do README. Nove anteriores e oito novos cobrindo dados inválidos, ausências, degraus de carga, API instalada e objetivos simulados, reprodução, desconexão, expiração, thread bloqueada e cadastro. O teste de cadastro revelou que a prévia consultava uma raiz fixa. A correção usa o mesmo diretório selecionado para escrita e leitura.

As quatro telas foram inspecionadas com Qt offscreen. O backend sem janela inicialmente não encontrou fontes. O ensaio carregou Segoe UI e Consolas instaladas no Windows. Em 1920 × 1000, catálogo de seis séries em cerca de 0,74 s. Avanço acelerado pelo cursor nas 984 posições da ASA-002 com processamento de eventos em 8,00 s de relógio e 7,92 s de CPU, pico de memória residente de 104,44 MiB via GetProcessMemoryInfo. Medida pontual, sem temporização natural nem KSP. A consulta de processos por tasklist estava indisponível no isolamento.

## Pendências

KSP fechado durante os ensaios. Verificar visualmente o sentido do roll e a potência comandada contra o painel, saldos e condições disponíveis na campanha, pausa e retomada do servidor, atualização de inventário, custo em FPS e estabilidade de longa duração. Sem campos universais de limites de altitude ou velocidade na API instalada. A ausência de evento de reconexão na ASA-002 impede validar esse cenário pelo histórico.
