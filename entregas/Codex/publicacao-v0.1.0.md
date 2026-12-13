# Publicação inicial — 13/12/2026

O remoto origin foi configurado no GitHub e não apresentou referências anteriores. Destino autorizado para o primeiro commit e a tag anotada v0.1.0 na branch main. A restrição de publicação da fundação foi atualizada para exigir autorização explícita.

A revisão removeu nomes pessoais dos documentos e adotou identificação coletiva nos metadados e na licença MIT. O .gitignore passou a abranger também segredos locais, arquivos de campanha e outros formatos binários. A seleção para o commit é explícita.

Os seis testes da fundação passaram novamente com unittest. Não houve alteração em código ou testes. ASA-000 permanece concluída, ASA-001 aguarda voo manual. Nenhum dado de voo acompanha esta versão.

Para verificar o envio, compare git rev-parse HEAD com a branch main e o commit apontado pela tag em git ls-remote origin. Confira a árvore de arquivos do commit remoto.
