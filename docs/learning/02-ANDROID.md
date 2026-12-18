# Do toque à imagem no ecrã

Parte de `app/src/main/java/pt/adega/mobile/`. `MainActivity.kt` entra em Compose. `ui/AdegaScreen.kt` escolhe a área visível, `ui/AdegaViewModel.kt` coordena pedidos, `data/AdegaRepository.kt` implementa o transporte. Compose volta a executar funções que leram estado alterado. Um heartbeat pode prolongar uma autorização sem alterar o que aparece no ecrã.

Compara `applyControl` e `handleFailure`. O primeiro preserva o estado visual quando a geração e a posse são equivalentes. O segundo fecha a entrada contínua antes da recuperação. `refresh` consulta o estado autorizado. Uma leitura pode repetir-se sem reproduzir um clique.

Em `ui/PrecisionTouchpad.kt` começa o gesto. Segue-o até `data/InputSocket.kt` e `backend/core_v2/ws_input.py`. O teclado de `ui/LiveKeyboard.kt` também é entrada sensível. Nunca imprimas as teclas para medir latência. Mede o intervalo entre envio e confirmação.

**Laboratório** · Executa `./gradlew testDebugUnitTest --tests '*SyncTest'` num ambiente Android preparado. Lê o teste recoveryReadsBeforeHeartbeatWithoutActions. Troca mentalmente o pedido de estado por um clique e explica por que o contador de ações deixaria de ser zero.
