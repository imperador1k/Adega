# Estabilidade e validação

## Reproduzir a intermitência

Na RC1 (6271bb7), um teste temporário colocou o ecrã inicial no estado de proprietário com controlo ativo. O ensaio manteve um pedido `quiet=true` pendente através de um bloqueio controlado no executor. A árvore semântica passou de «Libertar» ativo para desativado e novamente ativo ao terminar. Duas capturas da janela em Robolectric, com renderização nativa e animação de entrada concluída, diferiam em **1 223 píxeis** usando a métrica AE do ImageMagick. O ensaio isola o caminho do pedido silencioso em JVM. Não mede fotogramas do telefone de Miguel.

A regressão permanente `SyncTest.delayedHeartbeatDoesNotChangePixelsOrBlockInput` usa o agendador real com um repositório de teste. Atrasa o heartbeat, compara a árvore semântica, a referência do estado e os bitmaps antes, durante e depois e envia um movimento e uma tecla. O teste exige **zero diferenças** com `Bitmap.sameAs` e verifica a contagem de comandos aceites.

## Causas e decisões

- Em `AdegaViewModel`, `quiet` apenas conservava a mensagem. O mesmo `busy` bloqueava o executor e desativava controlos em `AdegaScreen`, `Home`, `Remote`, `SocialScreen` e `Welcome`. Mesmo um pedido bem-sucedido podia alterar cores e estados de interação duas vezes.
- A exclusão interna usa agora `inFlight` no thread principal e um único executor de transporte local. Apenas ações explícitas e operações de entrada como a descoberta mostram ocupação. Uma ação durante uma sincronização pode ficar em espera. A sessão, a visita, as permissões e o controlo são conferidos antes de a executar. Não há repetição automática de comandos com efeitos.
- A fila de entrada continua a aceitar movimentos e teclas durante uma renovação. Aguarda a resposta para enviar em série. Uma troca de geração, falha ou perda de autorização invalida o trabalho antigo. Uma ligação muito lenta ainda pode atrasar o envio. A cadência do heartbeat continua em 10 segundos. Uma renovação vencida espera pela conclusão do pedido em vez de testar o bloqueio a cada 25 ms.
- O prazo do servidor varia mesmo com o mesmo titular. A renovação desse prazo por si só deixou de publicar um novo estado visual. O servidor continua a decidir a validade do comando. O modelo conserva as diferenças de titular, geração e posse. Os contadores e a latência passam a um estado separado lido apenas no diagnóstico expandido.
- Os resultados de `JSONObject` eram diferentes por referência. As respostas sociais idênticas passam a reutilizar o estado anterior e uma consulta silenciosa deixa de apagar mensagens de ações. Os pedidos de acesso e convidados usam chaves por identificador, tal como a música. A lista de permissões e as alterações reais do convívio continuam observáveis. Os ciclos de 5 e 4 segundos acompanham o separador e o primeiro plano. Esperam pela disponibilização do executor quando há sobreposição.
- A inspeção de `Presentation`, `Components`, `Remote` e do teclado mostrou que as entradas já estavam associadas ao destino e o editor à geração do comando. Foram conservadas as dimensões, as chaves de composição, a posição de deslocamento, a seleção do separador e as transições. O estado Compose imutável já permite igualdade estrutural e observação local. A migração para StateFlow por si só não eliminaria as transições espúrias.
- O teste de composição conta execuções de um observador do estado global com `SideEffect`. Não representa a contagem de todas as recomposições nem uma medição de jank. O teste de três minutos avança os relógios do Looper e do Compose, com pelo menos 18 renovações e 37 consultas sociais incluindo a inicial. Mede a posição de um elemento depois de fazer scroll e confirma a seleção de Social.

## Evidência de teste neste ambiente

| Verificação | Resultado |
| --- | --- |
| Compilação final | `assembleDebug`, `compileDebugAndroidTestKotlin` e `assembleRelease` concluídos. A variante release foi otimizada pelo R8 e ficou sem assinatura. O Gradle manteve a biblioteca nativa de desenho AndroidX sem remover os símbolos na variante debug |
| Lint | A primeira execução conjunta parou por um erro interno do detetor AndroidX ExperimentalDetector. A execução isolada e a repetição final de `lintRelease` passaram sem desativar detetores. Resultado final de 0 erros, 21 avisos e 2 sugestões. Os avisos referem versões disponíveis, recursos não usados, variantes de ícones, uma etiqueta redundante e recomendações de KTX e catálogo |
| APK final | O aapt2 confirmou `pt.adega.mobile`, código 3, nome `1.0-rc1`, ausência da marca de depuração, cópias de segurança desativadas, HTTP bloqueado, autoridade do FileProvider e configuração de confiança específica para o Acer. O certificado público empacotado é idêntico, byte a byte, ao da variante release da RC1 |
| Python, `backend/tests` | 220 testes aprovados |
| Python, `tests` | 82 testes aprovados |
| Python, `tools/deployment-checks` | 8 testes aprovados |
| Kotlin, `tools/mobile-checks` | 11 programas executados, 188 verificações reportadas pelos próprios programas |
| Testes Android locais, incluindo Robolectric API 35 | 24 testes aprovados no conjunto permanente, dos quais 19 novos. Nenhum ignorado |
| Casos de `androidTest` | 5 casos adicionais aprovados com adaptação temporária do executor e da regra Compose para JVM. A suite original foi compilada. ADB não detetou dispositivos |
| Imagens em repouso | Com o heartbeat atrasado, bitmaps iguais antes, durante e depois da sincronização. Os movimentos e o teclado foram enviados em série após a resposta |
| Três minutos simulados | Passaram as verificações de Social, scroll e estado global. O teste de convidado confirmou a reutilização do resultado e a suspensão em segundo plano |
| Alteração de controlo e falhas | Passaram os casos de mudança de geração, ação em espera, perda de sessão, falha e recuperação de comunicação |
| Teclado | O conteúdo do editor preservou o foco e o texto. O ensaio da janela completa não estabilizou no Espresso com Robolectric, pelo que o teste local isola o conteúdo real do diálogo. O IME e a janela no telefone continuam por validar |
| Atualizador | Disponibilidade, repetição, adiamento, consulta manual, indisponibilidade, formatos inválidos, limites, redirecionamento, progresso, cancelamento por erro, hash, tamanho, identidade, código, certificado, APK de depuração e downgrade. As comparações de identidade Android usam dados de teste |
| Website | `node --test release.test.mjs` com dois testes aprovados e `npm run build` com distribuição desativada |
| Preparação da entrega | Build Tools 37 recusaram o binário sem assinatura. O preparador recusou a variante debug e uma impressão de certificado inesperada. Um pacote vazio de ensaio assinado com certificado descartável numa pasta temporária permitiu testar a preparação sem escrita pública, a recusa de hash diferente, a aprovação exata e a recusa de repetição do código. A compilação isolada do website continha os mesmos bytes do pacote de ensaio. Nada desse ensaio foi publicado |

Os testes de rede em JVM usam respostas controladas, sem tocar na sessão real do Acer. Os resultados de JVM, dos testes Python e do website não substituem a aceitação física. As compilações e o lint foram executados localmente. O fluxo de GitHub Actions está versionado e não foi executado remotamente nesta entrega.

## Antes da publicação

1. No telefone ligado ao Acer, observar Início, Social, Perfil e Comando durante vários minutos. Repetir com convívio ativo e convidado. Usar Layout Inspector com contagem de recomposições e System Trace ou Perfetto para obter tempos reais de fotograma. Confirmar estabilidade visual com animações ativas, incluindo diálogos e rotação.
2. Durante a renovação, fazer movimentos rápidos, arrastos, cliques e escrita com composição do teclado do sistema. Confirmar o destino na televisão e a latência. Testar com dois dispositivos reais, revogar uma permissão e mudar o titular enquanto há entrada em espera. Verificar que nenhum comando antigo é aceite.
3. Cortar Internet mantendo a rede local. Repetir com perda de Wi-Fi, expiração, regresso do segundo plano e restauro por Keystore. Confirmar que continuam a funcionar a descoberta, TLS/WSS, MusicBrainz quando existe Internet, perfis, Party Mode e sessão dedicada do Acer.
4. Num dispositivo de testes, validar duas versões release assinadas pelo proprietário. Verificar adiamento, interrupção, autorização de origem recusada e concedida, cancelamento no instalador, atualização concluída e persistência da sessão. Repetir em Android 8 e numa versão recente, incluindo o nível 37. Testar o PackageManager com APKs reais de outro pacote e outro certificado. Validar o domínio final, MIME, disponibilidade e SHA-256 após aprovação.
