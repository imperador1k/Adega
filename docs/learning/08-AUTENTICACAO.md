# Identidade, confiança e posse

`IdentityService.login` e `resume` em `backend/core_v2/identity.py` tratam entrada e regresso. No Android, `TrustedSessionStore.kt` usa AndroidKeyStore e cifra autenticada. A chave da sessão local e a chave de distribuição do APK têm funções diferentes. A primeira protege dados neste aparelho. A segunda identifica o autor de uma atualização.

A gestão da sala chama `owner()` em `afterhours/api.py`. O servidor consulta auth/me no Core. Alterar um botão no navegador não permite passar essa verificação. Um jogador recebe um bilhete Party restrito à sala. O proprietário pode ter ambos os papéis, preservando a sessão do comando.

**Exercício** · Segue a rejeição de um bilhete Party num pedido de anfitrião em `afterhours/simulate.py`. Depois procura a perda de controlo com sessão válida em `ControlManager`. Explica como um utilizador autenticado pode continuar sem autorização para mover o rato.
