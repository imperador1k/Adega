# Recuperar uma noite sem expor a festa

A base SQLite da festa está em `~/.local/state/adega-after-hours/party.sqlite3` na conta de manutenção. `Engine.__init__` cria seen para repetição de conteúdos, nights para resultados, custom para perguntas locais e checkpoint para a sala recuperável. O ficheiro inclui informação privada. Nunca o juntes a uma issue.

Quando o servidor volta, a recuperação pode regressar ao lobby. É preferível confirmar novamente o início a atribuir pontos com base num relógio interrompido. A presença em memória precisa de novas mensagens. O Core usa uma base separada aberta por `IdentityService`.

Em `deployment/rc8.sh`, a função snapshot verifica a integridade e recusa um checkpoint ativo. A API backup de SQLite obtém uma cópia consistente. A reversão de código preserva os novos resultados porque a RC8 não altera o esquema.

**Exercício** · Corre `python -B -m afterhours.manage validate` na raiz de Adega. Compara os ficheiros JSON do catálogo com os registos custom. Alterar o catálogo distribuído e modificar dados locais são operações diferentes.
