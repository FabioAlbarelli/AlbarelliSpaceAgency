# Práticas reutilizáveis

- Verificar a API instalada e fixar dependências diretas. Reutilizar ambientes e validar com pip check.
- Isolar entrada e saída dos cálculos. Testar indisponibilidade, retomada, unidades, valores ausentes e persistência em diretório temporário.
- Usar UTC, UUID, versão e identificador do experimento. Preservar arquivos por criação exclusiva. Separar dados brutos das evidências versionadas.
- Registrar cada problema com contexto, impacto, correção e verificação. Distinguir simulação de teste integrado. Relacionar mudanças de algoritmo a dados, hipótese, versão e resultado.
- Antes de publicar, revisar o índice, os autores e as tags, excluir dados pessoais e segredos, executar testes e comparar o commit remoto com a tag local.

- Separar identidade do experimento da conexão e do inventário. Testar reconexão, regressão de relógio e callbacks atrasados. Limitar espera inicial e marcar ausências explicitamente. Arredondar só na apresentação. Testar saída redirecionada no Windows com codificação restrita. Reprocessar dados preservados e conferir hashes após análise.

Separar a janela do trabalho bloqueante por fila e sinal de parada. Notificar gravação após flush. Testar cadastros em raiz temporária, reprodução sem serviços externos, desconexão, ausência, zero, erro e expiração. Na renderização sem janela conferir fontes e conteúdo visual. Medir uso de CPU e memória separadamente do impacto no sistema integrado.
