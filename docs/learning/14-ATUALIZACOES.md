# Quatro verificações independentes

A revisão Git identifica a origem. O SHA-256 identifica os bytes exatos. O certificado Android identifica quem assinou. O versionCode determina a ordem das atualizações. Um hash correto de um APK assinado pela pessoa errada continua a ser uma razão para bloquear a instalação.

No Android começa por `app/build.gradle.kts`, `ui/Updates.kt` e a pasta `updates`. No site lê `release.mjs`, `release.test.mjs` e `public/version.json`. A compilação do portal valida os dados declarados. Não alteres o manifesto antes de validar o APK oficial. O comando local deve funcionar mesmo sem conseguir consultar a distribuição.

Para o Acer usa [o manual coordenado](../RC8-INSTALLATION.md). Os serviços, GTK e a política têm verificações distintas. A atualização Android segue depois da confirmação do servidor. O portal pode continuar numa revisão anterior.

**Exercício** · Na raiz do site executa `node --test release.test.mjs`. Procura o caso em que o tamanho é conhecido mas o conteúdo mudou. Explica a diferença entre integridade e autenticidade.
