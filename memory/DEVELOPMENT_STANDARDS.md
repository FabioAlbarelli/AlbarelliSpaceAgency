# Práticas reutilizáveis

- Verificar a API instalada e fixar dependências diretas. Reutilizar ambientes e validar com pip check.
- Isolar entrada e saída dos cálculos. Testar indisponibilidade, retomada, unidades, valores ausentes e persistência em diretório temporário.
- Usar UTC, UUID, versão e identificador do experimento. Preservar arquivos por criação exclusiva. Separar dados brutos das evidências versionadas.
- Registrar cada problema com contexto, impacto, correção e verificação. Distinguir simulação de teste integrado. Relacionar mudanças de algoritmo a dados, hipótese, versão e resultado.
- Antes de publicar, revisar o índice, os autores e as tags, excluir dados pessoais e segredos, executar testes e comparar o commit remoto com a tag local.

- Separar identidade do experimento da conexão e do inventário. Testar reconexão, regressão de relógio e callbacks atrasados. Limitar espera inicial e marcar ausências explicitamente. Arredondar só na apresentação. Testar saída redirecionada no Windows com codificação restrita. Reprocessar dados preservados e conferir hashes após análise.

Separar a janela do trabalho bloqueante por fila e sinal de parada. Notificar gravação após flush. Testar cadastros em raiz temporária, reprodução sem serviços externos, desconexão, ausência, zero, erro e expiração. Na renderização sem janela conferir fontes e conteúdo visual. Medir uso de CPU e memória separadamente do impacto no sistema integrado.

## Migração de interfaces

Avaliar a arquitetura antes de implementar interfaces complexas. Priorizar uma aplicação web local com backend independente quando houver coleta contínua ou vários clientes. Separar interface, processamento e armazenamento. Garantir inicializadores independentes do diretório atual e verificar prontidão antes de abrir o cliente. Testar conflitos de porta, recarga, interrupções e encerramento restrito à instância. Preservar dados e configurações do usuário em atualizações, comparando hashes quando aplicável. Após validar a substituição, remover código obsoleto e dependências exclusivas. Usar histórico Git e tags para preservar versões. Não manter cópias paralelas. Verificar navegador e servidor sob as mesmas condições de rede antes de diagnosticar falhas.

Distinguir conectividade, atividade do produtor, persistência e idade de cada leitura. Usar relógio monotônico para duração e UTC para correlacionar registros. Exibir fonte, unidade e incerteza, separando observações manuais da instrumentação. Testar projeções com bases canônicas e singularidades. Exercitar persistência em árvore vazia e após reinício. Usar seletores de teste específicos quando o mesmo rótulo aparece em diferentes painéis.

- 13/12/2026 — Vincular autoridade à conexão, geração e identidade remota. Usar relógio monotônico e verificar validade novamente após leituras lentas. Não repetir operações de resultado incerto. Registrar intenção antes da escrita e distinguir envio de observação por ID.
- Testar com adaptador isolado e relógio controlado. Separar testes de transporte, interface, histórico e integração real. Verificar geometria dos painéis compartilhados, pois regras de grade herdadas podem deslocar colunas sem causar rolagem horizontal.

- 13/12/2026 — Uma projeção invertível pode usar a convenção errada. Testar pontos de orientação conhecida além da ida e volta. Preservar vetores, época, unidades e origem. Versionar inspeções locais com gravação atômica e distinguir consultas históricas de fluxo ao vivo.
- Avaliar isolamento com leitor deliberadamente bloqueado e medir separadamente da integração real. Em testes web verificar status HTTP da rota real além da interface com mocks. Uma colisão de nome entre histórico de notas e de inspeções passou no teste visual isolado. Usar instância de teste em porta efêmera quando houver servidor do usuário em atividade.

- 13/12/2026 — Congelar entradas, origem, versão e integração antes do experimento. Separar reconstrução com observações, calibração, verificação independente e previsão prospectiva. Comparar refinamento de passo com soluções analíticas e medir resíduos físicos separadamente.
- Materializar iteradores de passagem única antes de calcular resíduos em múltiplos canais. Testar recuperação sem o arquivo de origem. Nos gráficos, selecionar a curva SVG e não os ícones do cabeçalho. Isolar cálculos intensivos do interpretador usado pelo coletor.

## 0.3.2.1

Congelar fonte, versão, unidades e parâmetros antes do ensaio. Segmentar antes de extrair máximos e resíduos. Testar colisão de nomes, reprodução de legado, lacunas, mudança de configuração, regressões simultâneas e telas estreitas. Diferenciar dados sintéticos, reconstruções e validação prospectiva. Separar intenção, autorização, comando, observação e resultado.

## 0.3.3

Associar rótulos corrigidos por identificador imutável, origem e hash. Conservar exceções e decisões mesmo após reversão. Separar plano, autorização, execução e confirmação. Medir antecedência em relação ao evento observado. Distinguir ausência de alteração, perda de transporte e leitura vencida. Invalidar resultados assíncronos por vínculo e idade. Testar casos degradados, identificações divergentes e reinício do relógio. Em testes locais no Windows, manter servidor e navegador no mesmo contexto de rede.

## 0.3.3.1

Antes de ler uma propriedade condicional, conferir a capacidade do componente. Testar exceções declaradas e classes geradas em execução. Registrar a origem da falha por campo sem expor pilhas ou caminhos. Invalidar o resultado anterior no início de cada consulta. Distinguir fonte arquivada, vínculo, geração e contexto da leitura mesmo após falha, reconexão ou ausência da primeira amostra. Testar orçamento de massas separado da propagação dinâmica.

## Controle em malha fechada · 0.3.4

Isolar propostas determinísticas de autoridade e transporte. Vincular aprovação à identidade e invalidar após reconfiguração ou regressão temporal. Revalidar titular, idade, envelope e cancelamento entre escritas. Evitar filas de comandos antigos. Separar proposta, envio, leitura posterior e efeito físico. Testar saturação, anti-windup, perda de vínculo e transferência. Distinguir reprodução de entradas gravadas de integração dinâmica com realimentação. Preservar hashes, segmentar por sessão e declarar os graus de liberdade e atrasos ausentes em cada bancada.

## 20/12/2026 · canais independentes

Injetar a queda de cada canal separadamente com os demais saudáveis. Distinguir ausência da visualização de perda da fonte. Exigir identidade, titularidade e frescor na via alternativa. Testar permanência em tempo real e expiração com relógio controlado. Registrar código permitido, classe e motivo no ponto único de revogação. Preservar a saída segura de clientes antigos sem inventar autoria.

## 0.3.4.2 · supervisão de tarefas contínuas

Separar a titularidade da conexão, o progresso do executor e a idade da fonte. Renovar o prazo do executor por trabalho válido concluído. Verificar a implementação efetiva de ping do servidor e testar com o relógio da página parado. Exercitar perda de transporte, cancelamento entre escritas, liberação única e retomada explícita. Em testes de navegador, criar contexto explícito para múltiplas abas e aguardar a transição de componentes antes de selecionar modos.

Medir a revogação efetiva quando o cliente deixa de ler. Um timeout de ping curto pode ser seguido por uma espera longa de fechamento. Testar esse intervalo ponta a ponta e repetir a medição ao trocar a biblioteca de transporte. Evitar saturar a máquina de ensaio com várias regressões simultâneas ao medir prazos curtos.

## 0.3.5 · transições irreversíveis

Separar pedido, envio e efeito observado. Aceitar uma única próxima transição vinculada à identidade original, invalidar estados transitórios do segmento anterior e impedir repetição por timeout. Em testes de reconexão, considerar a janela sem primeira amostra.
