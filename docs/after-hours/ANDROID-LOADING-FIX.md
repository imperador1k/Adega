# After Hours Android — correção de carregamento

Base 542a06a. Alteração apenas no cliente Android. Não altera servidor, DNS, certificados, permissões nem website. Enquanto a página não apresentar a interface de jogador, mostra um ecrã Compose nativo, com limite de espera de 15 segundos, cancelamento e nova tentativa. Trata erros de rede, recursos essenciais, HTTP, TLS (sempre cancela) e renderer. Mantém allowlist e validação HTTPS. O QR original é preservado em novas tentativas. O jogo não funciona offline. Não foi reproduzido o ecrã preto num telemóvel real; a correção cobre os caminhos de falha identificados no código. Reservado código 7/1.0-rc5; confirmar que 7 não foi previamente distribuído. Testes de estado adicionados mas não executados nesta sessão.

## Validar
- Sem Wi-Fi e sem dados móveis: entrar com PIN, cancelar durante a espera; voltar e esperar mensagem de erro em até 15 s; repetir.
- Com Wi-Fi e DNS indisponível: mensagem, voltar e tentar novamente.
- Na ADEGA: PIN e QR, ligação válida, jogar uma ronda e voltar. Testar reload e rotação. Confirmar descoberta, controlo e login anteriores.
- No Android Studio executar `gradlew.bat testDebugUnitTest assembleDebug` e gerar release assinado com o JKS habitual. Verificar assinatura e versionCode. Não publicar antes dos testes físicos.
