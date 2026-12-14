# ADEGA Remote · Validação

## Ambiente e execução

Linux x86_64, JDK 25, Gradle Wrapper do projeto, plataforma e Build Tools Android 37. A referência para o APK foi uma cópia isolada de `4ed12e6`. Testes locais com dados de demonstração e sem ligação ao equipamento da ADEGA. A licença do SDK foi aceite com autorização do proprietário.

```bash
bash gradlew --max-workers=2 assembleDebug testDebugUnitTest compileDebugAndroidTestKotlin
"$ANDROID_HOME/build-tools/37.0.0/apksigner" verify app/build/outputs/apk/debug/app-debug.apk
python -B -m unittest discover -s backend/tests
```

Os programas independentes usam apenas os modelos e Kotlin/JVM. Com o compilador Kotlin disponível, estes comandos equivalem à execução local com o compilador incluído na distribuição do Gradle.

```bash
kotlinc app/src/main/java/pt/adega/mobile/domain/*.kt tools/mobile-checks/*.kt -d build/checks.jar
for src in tools/mobile-checks/*.kt; do
  kotlin -classpath build/checks.jar "$(basename "$src" .kt)Kt" || exit 1
done
```

## Compilação e tamanho

A variante debug compilou e passou a verificação de assinatura com apksigner. Os cinco testes JUnit passaram, incluindo quatro novos casos sobre o estado do comando, permissões e edição de texto. O quinto é o teste de exemplo do projeto. compileDebugAndroidTestKotlin também passou. O Gradle assinalou funcionalidades obsoletas para a versão 10.

| APK debug | Bytes |
| --- | ---: |
| Antes, 4ed12e6 | 12 587 832 |
| Depois, 2bb11a4 | 12 793 543 |
| Aumento | 205 711 (+1,63%) |

Medição em diretórios limpos com a mesma ferramenta de assinatura de desenvolvimento. Na segunda compilação, o Gradle reutilizou resultados de tarefas em cache e voltou a empacotar a aplicação. O tamanho de uma compilação incremental pode variar. As fontes, a fotografia e os ícones são locais. As capturas de revisão ficam apenas na documentação. A assinatura de desenvolvimento não serve para distribuição ao público.

## Verificações

- `bash gradlew --max-workers=2 lintDebug` terminou com zero erros, 21 avisos e duas sugestões. Os avisos incluem versões de ferramentas e dependências, catálogo Gradle, cores sem uso, ícones XML e bitmap, etiqueta redundante e uso de extensões KTX. Não houve atualização automática de bibliotecas nem supressão de avisos.

- Os 11 programas Kotlin passaram, com 188 verificações reportadas. Cobrem descoberta, prioridade, controlo, endereços, sincronização de texto, protocolo, touchpad, cadência, fila e deslocamento. Antes do redesign, LanConnectionCheck comparava o nome TLS com um endereço IP. A asserção foi alinhada com a identidade DNS já usada pelo cliente. A verificação TLS da aplicação não mudou.
- Na base, o conjunto Python concluiu 220 casos, com 206 sucessos e 14 ignorados pela suite. Os 14 requeriam Flask. Instalei Flask 3.1.3 no diretório de testes temporário e executei `PYTHONPATH=../httpdeps python -B -m unittest discover -s backend/tests -p 'test_*http.py'`. Os 14 passaram, cobrindo controlo, comando, Social e recuperação da sessão. O backend permaneceu inalterado.
- As quatro verificações de interação em ExperienceTest foram exercitadas numa execução local adaptada para Robolectric 4.18.1 e API 35. Cobrem separação de perfis, recriação do formulário com o mesmo ViewModel e limpeza à saída, limites de voto e remoção, pesquisa explícita e duplicados. Outros quatro cenários locais verificaram a navegação, o acesso em ecrã estreito, a orientação horizontal e o painel Social. Passaram os oito. O ensaio temporário adicionou as bibliotecas apenas ao processo local de teste. Não foi incorporado no Gradle. A versão instrumentada exige um dispositivo.
- Inspeção visual em 390 × 844 dp, 320 × 568 dp e 740 × 360 dp. A primeira revisão revelou falta de margens na entrada. Na revisão compacta, o nome do perfil de administrador partia a meio. Corrigi as margens, o contraste da fotografia e a disposição dos perfis. Voltei a renderizar e a verificar. [Ver capturas](../design/ANDROID_REDESIGN_REPORT.md).
- Sem dispositivo ADB ligado nem aceleração KVM. Não houve execução de connectedDebugAndroidTest, medições de latência, avaliação com TalkBack ou ligação real ao Acer.

## Ensaio no espaço, ainda por fazer

1. Abrir a variante debug num telemóvel de testes com acesso à rede da ADEGA. Em Android 37, negar a autorização local, abrir as definições e concedê-la. Testar descoberta, ausência do servidor, IP inválido, certificado inválido em ambiente isolado e regresso à rede.
2. Experimentar proprietário, administrador, recuperação pelo Keystore após reinício, troca de dispositivo, cancelamento e esquecimento. Usar dois telemóveis para validar a prioridade, expiração e revogação. Confirmar que o antigo controlador deixa de enviar gestos.
3. No Acer, verificar as oito aplicações do lançador, regresso, volume e reprodução. Confirmar toque, dois toques, pressão longa, deslocamento com dois dedos, sensibilidade e cancelamento ao sair do ecrã. Medir a latência na mesma rede com ambas as versões.
4. Num campo vazio de teste, escrever texto com acentos, editar no meio, apagar, usar sugestões do IME e premir Enter repetidamente. Confirmar a ordem e a ausência de texto duplicado após rotação ou perda de ligação. Não usar segredos.
5. Iniciar um convívio, rejeitar um pedido, aprovar outro, rodar o telemóvel durante a espera, delegar e revogar cada permissão, terminar o convívio. Validar o catálogo real, falha de rede, introdução manual, duplicados, votos simultâneos e remoção.
6. Confirmar margens das barras de sistema, orientação, teclado, fonte ampliada, TalkBack, vibração desativada, escala de animação zero e fluidez num dispositivo modesto.

Com um dispositivo ou emulador autorizado, executar `bash gradlew connectedDebugAndroidTest`. Os testes em `app/src/androidTest` exercitam Compose. O ensaio com o Acer é separado.
