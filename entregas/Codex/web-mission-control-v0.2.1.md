# ASA Flight Control v0.2.1 — Web Mission Control

13/12/2026 · Base v0.2.0, commit 990fa6a · [Operação e testes](../../README.md) · [API e instrumentos](../../docs/mission-control.md).

## Arquitetura entregue

Um processo FastAPI/Uvicorn em 127.0.0.1 serve o frontend compilado. REST para consulta, cadastro e ciclo da coleta. WebSocket para estados e amostras. O backend retém o coletor e grava independentemente do número de abas. Travas por projeto protegem servidor e monitor, inclusive entre modo web e CLI. O navegador aguarda a resposta de saúde. Parar.bat solicita encerramento à instância registrada localmente. Vite pode atuar separadamente em desenvolvimento. A bandeira original permanece única, com recorte externo circular por CSS.

O painel abre uma prévia histórica no máximo ASL da série mais recente quando disponível. A coleta exige ação explícita. Não há comandos de voo, alteração de campanha ou algoritmos de pilotagem.

## Inventário

- Criados Parar.bat, src/launch.py, src/collector.py, src/library.py e src/web.py. O catálogo e o cadastro passaram para Python sem dependência da interface. O analisador pós-voo e o coletor CSV continuam compartilhados.
- Criados em frontend os arquivos index.html, main.tsx, model.ts, instruments.tsx, style.css, package.json, package-lock.json, tsconfig.json, vite.config.ts, playwright.config.ts e tests/control.spec.ts. Criados tests/test_launch.py e tests/test_web.py.
- Alterados Iniciar.bat, Instalar.bat, .gitignore, requirements.txt, src/asa.py, src/analysis.py e tests/test_control.py. Entrada CLI centralizada em src.launch. Atualizados README, CHANGELOG, ROADMAP, docs/mission-control.md, telemetry/README.md e os três documentos de memória. Este relatório registra a migração.
- Removidos src/mission_control.py, src/instruments.py, quatro testes específicos da janela e quatro capturas temporárias do desktop. Mantidos os 13 testes independentes. A implementação anterior continua na tag v0.2.0.
- Retirados PySide6, PySide6_Addons, PySide6_Essentials e shiboken6 6.9.3 do ambiente e dos requisitos. O instalador inclui uma etapa condicional de remoção para atualizações. Adicionados FastAPI 0.128.0, Uvicorn 0.40.0, websockets 16.0, httpx 0.28.1 e dependências fixadas. Mantidos kRPC 0.8.0 e protobuf 7.37.0. Frontend com React e React DOM 19.2.4, TypeScript 5.9.3, Vite 7.3.2, react-markdown 10.1.0, remark-gfm 4.0.1, lucide-react 0.577.0, tipos e Playwright 1.58.2. Árvore npm registrada no lockfile.

## Evidência e validação

1. Python 3.13.17, Node 26.14.0 e npm 11.21.3. Instalação repetida de outro diretório, npm ci, checagem TypeScript e compilação de 1.994 módulos aprovadas. pip check sem conflitos. npm avisou sobre a política de scripts do esbuild e Node sobre depreciação interna no Playwright. Os testes concluíram.
2. 22 testes Python aprovados. Incluem REST, recusas de origem, documentos, histórico temporário, criação exclusiva, contratos indisponíveis, WebSocket com duas abas, reconexão sem assinantes intermediários, leitura inválida, parada, exclusão mútua e conflito de porta. O teste WebSocket inicial usou host de teste fora da lista local. Corrigida a URL do cliente para loopback sem relaxar a validação.
3. Dois testes Playwright aprovados no Edge. Inspeção das quatro telas em 1920 × 1080, verificação de largura em 390 × 844, Markdown, reprodução, recarga e segunda aba. Queda e retorno do canal simulados com valores zero, ausente, inválido e potência. A porta 8000 retornou erro 10048. A alternativa 8001 funcionou. Segunda chamada de Iniciar.bat de outro diretório reutilizou a instância. Parar.bat encerrou o backend testado. O teste usou --no-browser e o Edge da suíte, sem acionar o navegador padrão.
4. O isolamento separou o servidor inicial do navegador. Após interromper o ensaio isolado, os dois foram testados no mesmo ambiente. A primeira verificação do proxy encerrou Vite durante a indexação. A repetição aguardou a interface renderizar no Edge, confirmou HTTP 200, API 0.2.1, WebSocket e a ASA-002 em desenvolvimento separado.
5. [ASA-001](../../missions/ASA-001.md), Explorer I Rev. 01, quatro sessões 0.1.0 identificadas na ficha, grupo contínuo de 3.074 linhas. [ASA-002](../../missions/ASA-002.md), Explorer II Rev. 01, sessão 77159224981e4c828b523f1107c96e93 da 0.1.1, 984 linhas, três incompletas. Inspeção da comparação histórica. SHA-256 dos cinco CSVs e dos três HTML inalterados. Nenhuma nova missão de voo.
6. Inspeção final sem módulos de interface desktop, imports Qt ou pacotes PySide6 na .venv. Sem diretório de cópia da aplicação substituída. Permanecem referências históricas e a limpeza condicional no instalador. Capturas temporárias removidas. Ambientes, node_modules, dist, caches, travas, segredos, telemetria e relatórios gerados permanecem fora do Git.

## Limites

KSP fechado durante esta entrega. Faltam validação com servidor kRPC em voo, persistência durante interrupções reais, atitude, potência, contratos da campanha, FPS e sessão longa. Reabrir a página recompõe o último estado e os eventos recentes. O gráfico em tempo real é local à aba. Arquivos grandes podem aumentar o tempo de leitura do catálogo e o uso de memória. A instalação requer acesso aos pacotes, a operação normal é local. Publicação autorizada na main e tag anotada v0.2.1, sem reescrita das versões anteriores.
