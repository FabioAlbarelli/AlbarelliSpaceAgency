# ASA Flight Control 0.1.1

Monitor passivo para Kerbal Space Program 1.12.5.3190 no Windows.

No PowerShell, na raiz do projeto, execute `.\Instalar.bat` para conferir o ambiente Python 3.13. O instalador reutiliza .venv, cria um ambiente se ausente e usa pip com a versão fixada em requirements.txt.

1. Com o servidor kRPC 0.8.0 ativo em 127.0.0.1 porta 50000, execute `.\Iniciar.bat --probe`. Autorize a conexão no jogo se solicitado. A consulta termina sem gravar.
2. Execute `.\Iniciar.bat` para ASA-001 ou informe outra missão com `.\Iniciar.bat --mission ASA-002`.
3. Entre em voo manual. Confira o veículo e o caminho do CSV no terminal ASA - Mission Control. Aguarde a primeira leitura antes da decolagem.
4. Encerre com Ctrl+C. Registre todos os UUIDs gerados na ficha da missão.

Execute `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` para testar sem KSP.

Consulte o [dicionário de dados](docs/telemetria.md), a [memória](memory/MEMORY.md) e o [registro de voo](missions/ASA-001.md).

## Código aberto

A versão inicial corresponde à tag `v0.1.0` na branch `main`. O código do ASA usa a [licença MIT](LICENSE). KSP e kRPC são dependências externas com licenças próprias. Instale o jogo e o mod kRPC 0.8.0 separadamente.

## Confiabilidade e pós-voo

Para identificar uma revisão use `.\Iniciar.bat --mission ASA-002 --revision "Rev. 02"`. Encerre o monitor entre voos distintos. O monitor permanece passivo.

Na raiz, gere gráficos SVG e estatísticas em um HTML local, sem dependências adicionais.

```powershell
.\.venv\Scripts\python.exe src/postflight.py --flight "Rev. 01" ASA-001*.csv --output telemetry/voo-01.html
.\.venv\Scripts\python.exe src/postflight.py --flight "Rev. 01" ASA-001_4e*.csv ASA-001_8b*.csv ASA-001_a5*.csv --flight "Rev. 02" ASA-002*.csv --output telemetry/voos.html
```

O segundo exemplo requer CSVs de outro voo. Cada --flight recebe um rótulo e padrões relativos a telemetry. Escolha um nome de saída novo. Abra o HTML no navegador. As colunas têm escalas próprias. Confira as sessões antes de comparar. Consulte o [relatório 0.1.1](entregas/Codex/telemetry-reliability-v0.1.1.md).
