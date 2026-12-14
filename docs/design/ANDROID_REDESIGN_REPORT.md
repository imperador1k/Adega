# Revisão de produto · ADEGA Remote

[Sistema visual](ANDROID_DESIGN_SYSTEM.md) · [Percursos](ANDROID_UX_FLOWS.md) · [Testes e limitações](../testing/ANDROID_VALIDATION.md)

## Revisão visual

Capturas da interface Compose com dados fictícios em Robolectric, API 35. A atividade de teste não inclui as barras e permissões do dispositivo final. O estado do comando foi introduzido pelo teste, sem estabelecer uma ligação ao Acer.

| Entrada | Início | Comando |
| --- | --- | --- |
| ![Entrada](previews/entry.webp) | ![Início](previews/home.webp) | ![Comando](previews/remote.webp) |

| Convidado | Música | Perfil |
| --- | --- | --- |
| ![Convidado](previews/guest.webp) | ![Sugestões](previews/social.webp) | ![Preferências](previews/profile.webp) |

[Acesso do anfitrião](previews/host.webp) · [Comando horizontal](previews/wideremote.webp)

## Experimentar sem integrar na main

Num clone do repositório, com as alterações pessoais guardadas, JDK compatível e Android SDK 37 instalados, executar a partir da raiz.

```bash
git fetch origin
git switch feature/adega-premium-android
bash gradlew assembleDebug
```

Em Android Studio, selecionar o módulo app, variante debug, e executar num telemóvel de testes. Em alternativa, com um dispositivo Android autorizado por ADB, executar `bash gradlew installDebug`. O ficheiro gerado fica em `app/build/outputs/apk/debug/app-debug.apk`. O identificador é o mesmo da aplicação existente. Uma instalação com a mesma chave pode substituí-la. Uma assinatura diferente impede a atualização. Para preservar a instalação atual, usar outro dispositivo.

## Ponto de partida

A referência é o commit 4ed12e6 de imperador1k/Adega. A interface anterior concentrava a entrada, o endereço e os modos de laboratório no mesmo ecrã. O comando já tinha captura relativa, pressão longa, deslocamento com dois dedos, sensibilidade e sincronização do teclado. Social já tinha permissões e MusicBrainz. O objetivo foi tornar estes percursos mais claros sem substituir o cliente.

Gradle 9.6.0, Android Gradle Plugin 9.5.3, plugin Compose Kotlin 2.2.10, Compose BOM 2026.02.01, OkHttp 4.12.0, Android 26 a 37. Mantêm-se o módulo app, o identificador pt.adega.mobile, os manifestos e os contratos. Não foi adicionada nenhuma dependência Gradle à aplicação.

## Mapa do código

1. MainActivity controla autorização, proteção de janela e ciclo de vida. AdegaScreen decide a navegação. Welcome separa a entrada de convidado, credenciais, recuperação e diagnóstico.
2. Presentation traduz o estado do comando em texto e ações. Home contém o lançador e as preferências. AdegaViewModel guarda localmente apenas as novas preferências de sensibilidade e vibração, distingue falhas TLS na descoberta e evita expor o endereço na mensagem de sucesso.
3. Remote organiza o touchpad e a folha de opções. PrecisionTouchpad preserva os limiares e a interpretação dos gestos. LiveKeyboard preserva TextFieldValue, a composição e o reinício do editor após Enter. Não foi introduzida replicação de comandos.
4. SocialScreen trata dos pedidos, autorizações e acessos temporários. Music contém a pesquisa, as sugestões e os votos. O estado do catálogo é isolado por convívio. O painel partilhado AudioKeys recebe as ações permitidas por cada fluxo.
5. O código de domínio, os clientes HTTPS/WSS, o armazenamento seguro, a CA e o backend estão inalterados. A prioridade de controlo continua validada no servidor. A interface não é um mecanismo de autorização.

## Resultado

A compilação debug passou, com 12 793 543 bytes (+1,63%). A validação local cobriu a apresentação e a lógica com dados de teste. A aceitação final depende do ensaio com dois telemóveis e o Acer, em especial da troca de comando, da recuperação de sessão, do teclado e das permissões de convidado. Rever primeiro o percurso de um convidado novo e depois o do anfitrião. Ver a [lista de validação](../testing/ANDROID_VALIDATION.md).

## Limites de produto

- O Core devolve identificador de gravação MusicBrainz, título e artista. Não há excertos ou imagens licenciadas nesse contrato. O disco é uma ilustração. Uma integração futura precisa de uma fonte que autorize o uso, com direitos territoriais, correspondência da gravação, limites, gestão de foco e interrupção no telemóvel. Não foi validado um fornecedor com essas garantias. O áudio da televisão permanece independente.
- O protocolo não contém um ciclo seguro de pressionar e libertar botões em caso de desconexão. Arrastamento contínuo fica pendente. Dois toques rápidos continuam a produzir dois cliques ordenados.
- A autorização de convidado é temporária. O servidor não expõe cancelamento do pedido. A reprodução em curso, o volume absoluto e o êxito visual da abertura de aplicações não são inferidos.
- A variante de desenvolvimento continua a ser a única com acesso ao serviço. Preparar um lançamento exige uma revisão separada do certificado, das permissões e da assinatura. Não publicar o APK de debug na página de boas-vindas.
