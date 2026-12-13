# Entrega ASA Flight Control v0.1.0 — 13/12/2026

## Escopo e arquivos criados

- Execução local em src/asa.py, requirements.txt, Instalar.bat e Iniciar.bat.
- Governança em AGENTS.md, README.md, ROADMAP.md, CHANGELOG.md e .gitignore.
- Referências em docs/telemetria.md, memory/MEMORY.md, memory/LESSONS_LEARNED.md e memory/DEVELOPMENT_STANDARDS.md.
- Histórico em missions/ASA-000.md e planejamento em missions/ASA-001.md.
- Organização em vehicles/README.md, telemetry/README.md e tools/README.md.
- Verificação em tests/test_asa.py e este relatório em entregas/Codex/fundacao-v0.1.0.md.

## Decisões

Monitor passivo, sem comandos de voo, piloto automático ou acesso a campanhas. TCP local e streams limitados a 5 Hz com callbacks, cópia protegida por trava e escrita por amostra. Reconexão após 3 s em falha de comunicação. Sessões UUID por segmento para renovar referências e inventário. CSV com versão, missão e veículo. O ajuste individual do motor representa sua solicitação de potência. Consulte [unidades e referências](../../docs/telemetria.md).

## Evidências

- Instalar.bat encontrou kRPC 0.8.0 e protobuf 7.37.0 já instalados. pip check sem conflitos.
- Seis testes aprovados com `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. Cobertura de propriedades da biblioteca instalada, cadastro simulado, callbacks, TWR, falha e nova tentativa, CSV temporário com pausa, UT repetido, estágio, valores ausentes e sessões distintas.
- O isolamento de rede causou timeout. Fora do sandbox, após corrigir o nome da propriedade para game_scene, Iniciar.bat --probe retornou código 0, space_center e pausa ativa. Streams reais de cena e pausa responderam. Conexões encerradas.
- Git iniciado localmente, sem remoto, commit ou publicação. git status e git check-ignore confirmaram exclusões.

## Uso e pendências

Na raiz execute `.\Instalar.bat`, depois `.\Iniciar.bat --probe` com servidor ativo e `.\Iniciar.bat` para ASA-001. Entre em voo manual e acompanhe o terminal. Ctrl+C encerra. Registre os CSVs de telemetry na ficha da missão.

ASA-000 registrada conforme resultados fornecidos. Nenhum voo realizado nesta entrega. Validar sensores reais, taxa efetiva, custo em FPS e lacunas na ASA-001. Mudanças de estágio ou reconexão podem dividir o voo em vários arquivos. Streams assíncronos podem representar instantes diferentes.
