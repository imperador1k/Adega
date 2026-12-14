# ADEGA Remote · preparação da versão 1.0

A branch `feature/adega-final-polish-and-updates` parte de `release/adega-v1.0-rc1` no commit `6271bb7`. A aplicação mantém `pt.adega.mobile` e o nome existente `1.0-rc1`. O código interno passa de 2 para 3 para permitir instalar este candidato sobre a RC1. Não foi declarada a versão final. Antes de assinar, confirma o maior código já instalado ou publicado. Em `app/build.gradle.kts`, escolhe um código estritamente superior a esse valor para cada novo artefacto distribuído e define o nome aprovado pelo proprietário.

- [Diagnóstico, testes e validação física](VALIDACAO.md)
- [Preparação e aprovação no website](https://github.com/imperador1k/Adega-Website/blob/feature/adega-final-polish-and-updates/PUBLICACAO.md)

## Instalar e validar no Android Studio

1. Abre o projeto da raiz do repositório, na branch indicada, com Android Studio compatível com o Android Gradle Plugin 9.5.3. Usa o wrapper Gradle do projeto, JDK 25 e o SDK Android 37.0 com Build Tools 37.0.0. Seleciona o SDK local e sincroniza o Gradle.
2. Em **Build Variants**, seleciona `debug` para um equipamento de testes ou emulador Android 8 ou superior. Liga a depuração USB e confirma o dispositivo na janela de execução. Usa **Run**. Não instales debug sobre o telefone com release, pois a chave de depuração é diferente e desinstalar elimina a sessão de confiança.
3. No telefone já configurado, usa apenas o APK release assinado com a mesma chave e código superior. A RC1 original ainda não contém o atualizador. A primeira passagem para esta branch requer abrir o APK manualmente, confirmar o nome e a origem e aceitar a atualização do Android. Uma alternativa local é `adb install -r "$APK"` no dispositivo de testes autorizado. Não forces um downgrade. Não desinstales a app para contornar uma incompatibilidade de assinatura.
4. Confirma a permissão de rede local quando aplicável. Testa descoberta, restauro da sessão e comando na rede do Acer. A autorização de instalação é separada da ligação ao Acer e só é pedida ao tentar instalar um APK verificado.

### Verificação reproduzível

```sh
bash gradlew --max-workers=2 testDebugUnitTest compileDebugAndroidTestKotlin
bash gradlew --max-workers=2 lintRelease assembleDebug assembleRelease
# Com dispositivo de testes ligado
bash gradlew connectedDebugAndroidTest
```

Os testes de interface em JVM usam Robolectric com API 35. A primeira execução precisa de acesso ao repositório Maven. O teste UpdateCardTest grava as imagens em `app/build/review/`. Os binários de compilação ficam em `app/build/outputs/apk/`. A compilação normal de release é deliberadamente não assinada.

## Atualizar com consentimento

O arranque verifica a distribuição em segundo plano, no máximo uma vez por 24 horas, incluindo falhas. **Perfil → Procurar atualizações** permite uma consulta manual. Antes da autenticação, usa **Opções avançadas de ligação**. Uma falha automática de Internet é silenciosa. Uma verificação manual explica a indisponibilidade. **Mais tarde** evita repetir o aviso automático desse código. A versão continua acessível através da consulta manual.

A consulta de Internet usa um cliente OkHttp independente, sem token, cookies, DNS local ou certificado privado do Acer. O cliente aceita apenas a origem HTTPS definida em `updates/Release.kt`, sem redirecionamentos. A origem vem da página inicial configurada no repositório do website. É importante garantir a continuidade de `https://adega-site-kappa.vercel.app/version.json` antes de distribuir a aplicação. O endereço é público e não contém informação da rede privada.

O manifesto determina o código e o caminho versionado. A aplicação limita a resposta a 16 KiB, exige os campos tipados e recusa outros caminhos. O APK fica na cache privada e tem limite de 128 MiB. A transferência pode ser cancelada e uma nova tentativa começa do início. A aplicação verifica o comprimento efetivo e o SHA-256, consulta os metadados Android com PackageManager, exige o mesmo identificador, nome anunciado, código exato superior ao instalado e o mesmo conjunto não vazio de certificados atuais. Recusa APKs de depuração. A rotação de chaves exige uma migração planeada.

Quando o utilizador escolhe instalar, o sistema pode abrir as definições de autorização desta origem. Ao regressar, toca em **Continuar**. A aplicação repete a leitura e as verificações antes de partilhar um URI temporário com permissão de leitura com o instalador do sistema. O Android faz a confirmação final e valida o pacote. A abertura do instalador não é tratada como prova de instalação. Se o processo for terminado, uma transferência incompleta não é retomada. Os resíduos na pasta de atualizações com mais de um dia são removidos numa verificação posterior.

## Publicação semiautomática

1. Revê o commit e os resultados da validação Android. O fluxo `android-validation.yml` usa permissões de leitura e executa testes, lint e builds sem enviar artefactos para a Internet. Para um repositório onde o fluxo ainda não está na branch predefinida, usa um pedido de integração com alterações Android. A execução manual pelo GitHub fica disponível quando o fluxo estiver na branch predefinida.
2. Após validação física, em **Build → Generate Signed Bundle / APK → APK → release**, assina localmente com a chave existente. Guarda o ficheiro fora do Git. Não partilhes chaves, credenciais, palavras-passe nem ficheiros de assinatura com o CI.
3. Na branch de publicação do website, segue o [guia de aprovação](https://github.com/imperador1k/Adega-Website/blob/feature/adega-final-polish-and-updates/PUBLICACAO.md). O primeiro comando calcula os metadados sem os publicar. Só depois de o proprietário rever o binário, o certificado público, o código e as notas é que deve aprovar o SHA-256 exato. Aprovar no script prepara ficheiros locais. Publicar exige uma decisão separada do proprietário.
4. Compila o site, revê o conjunto de alterações e publica o manifesto e o APK aprovados em conjunto. Verifica o hash da resposta pública e a atualização sobre uma versão anterior. Mantém a distribuição desativada em caso de dúvida. O site funciona com `{"available":false}`.

## Capturas do componente

O ensaio em Compose representa a passagem da RC1 (2) para este candidato (3), com progresso de demonstração. Os ecrãs mostram o componente renderizado em JVM, antes da instalação de sistema. Nenhum APK público foi usado.

| Disponibilidade | Transferência | Confirmação |
| --- | --- | --- |
| ![Atualização](offer.png) | ![Transferência](progress.png) | ![Confirmação](ready.png) |
