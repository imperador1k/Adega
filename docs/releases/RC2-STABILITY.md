# Validação da RC2 no Acer e no Android

**Publicação bloqueada.** Candidato 1.0-rc2, código 4, a partir de `48096ca`. O proprietário confirmou que o código 4 nunca foi instalado nem partilhado. Não substituir um APK já distribuído por outro com o mesmo código. Manter a correção de [arranque](HOTFIX-STARTUP.md) até validar o APK assinado.

## O que mudou

- Avahi anuncia `_adega._tcp`. Android aceita as variantes de pontuação e capitalização do NSD, tenta de novo uma resolução falhada e considera IPv4 privado do TXT ou do serviço resolvido. Continua a exigir protocolo 1, porta 9443, certificado válido para `adega.home.arpa` e verificações de saúde. A descoberta não atribui confiança. Não foi necessário alterar o publicador Avahi.
- Uma recusa por aplicação já aberta podia perder a causa no encaminhamento GTK e na ponte Unix. Um 503 isolado também pode indicar indisponibilidade da ponte ou falta de confirmação a tempo. Os registos disponíveis não identificam qual aconteceu no Acer. A ponte passa apenas códigos conhecidos, sem pormenores internos. O cliente antigo continua a receber uma falha se não conhecer a resposta.
- Após conflitos de abertura ou falhas transitórias reconhecidas, a aplicação consulta o estado. Perante perda de ligação suspende os comandos e antecipa uma leitura quando havia controlo conhecido. Após falhas de transporte sucessivas pode voltar a procurar o Acer. A geração e a autorização do servidor continuam a decidir o acesso. Não há retoma automática da posse, repetição de ações ou fecho forçado de aplicações.
- As teclas deixam de esperar pelo intervalo dos movimentos. Só o texto consecutivo é agregado no envio, até 256 unidades UTF-16. Mantêm-se a ordem, uma confirmação de cada vez e o descarte de entradas pendentes quando o controlo muda. Não há medições de latência no hardware nesta fase.

## Ponte no Acer já com o menu cinematográfico

A aplicação funciona com a ponte antiga, mas recebe erros genéricos. Para ver as causas específicas é preciso atualizar os dois extremos. Usar as branches `fix/adega-rc2-stability` de Adega e [fix/adega-rc2-bridge](https://github.com/imperador1k/ADEGA-OS/tree/fix/adega-rc2-bridge) de ADEGA-OS (b31c2ee). Não correr `install_bridge.sh` sobre o menu cinematográfico, pois instalaria o launcher antigo.

1. Em manutenção, fechar as aplicações, parar a sessão dedicada e os serviços de descoberta, TLS e Core pelos procedimentos da instalação. Confirmar que não reiniciam durante a troca. Usar a conta proprietária. Guardar cópias com permissões e proprietário dos três destinos fora das pastas de execução.
2. Confirmar os caminhos reais e os SHA-256 anteriores. Se divergirem, parar e comparar a instalação. Para a instalação padrão, a partir da pasta que contém os dois clones nas branches indicadas, executar as verificações abaixo.

```bash
python3 -I ADEGA-OS/scripts/deploy.py source
cmp Adega/backend/core_v2/kiosk_bridge.py ADEGA-OS/backend/core_v2/kiosk_bridge.py
base=/opt/adega-kiosk-pilot
core="$HOME/adega-pilot-v06"
bridge=backend/core_v2/kiosk_bridge.py
sudo sha256sum "$base/kiosk_remote.py" "$base/$bridge"
sha256sum "$core/$bridge"
```

| Ficheiro | SHA-256 anterior |
|---|---|
| kiosk_remote.py cinematográfico | `c5e8bd22880dc5083e6e314c53133ac3d8613e2b4583d04d4c6164bb773a45fc` |
| kiosk_bridge.py em ambos os destinos | `f277d7253700012c13ec90be0ddcf7d86f582149bf4f4c2ab61e96bc30a50d4a` |

3. Só depois de validar a base e as cópias, substituir os três ficheiros regulares com os modos padrão. Interromper à primeira falha.

```bash
sudo install -o root -g root -m 0644 ADEGA-OS/kiosk_remote.py "$base/kiosk_remote.py" &&
sudo install -o root -g root -m 0644 "ADEGA-OS/$bridge" "$base/$bridge" &&
install -m 0644 "Adega/$bridge" "$core/$bridge" &&
sudo cmp "$base/$bridge" "$core/$bridge" &&
cmp "$core/$bridge" "Adega/$bridge" &&
sudo python3 -I ADEGA-OS/scripts/deploy.py verify
```

4. Retomar a sessão e os serviços pela ordem normal da instalação. Verificar `avahi-browse -rt _adega._tcp` na mesma rede, porta 9443, protocolo 1 e endereço atual do Acer. Se falhar, voltar a parar, restaurar as três cópias e retomar os serviços. Não alterar certificados, base de dados ou isolamento do utilizador.

## Ensaio obrigatório com o APK final

No Android Studio, selecionar a branch de estabilidade, sincronizar Gradle e usar **Generate Signed Bundle / APK → APK → release** com a chave oficial local. Com as ferramentas do SDK no PATH, definir APK para o caminho real e ligar apenas o dispositivo de teste. Confirmar o certificado contra o APK oficial anterior e o identificador antes da instalação.

```bash
apksigner verify --verbose --print-certs "$APK"
aapt2 dump badging "$APK" | grep -E '^package:|application-debuggable'
sha256sum "$APK"
adb devices -l
adb install -r "$APK"
adb shell dumpsys package pt.adega.mobile | grep -E 'versionCode=|versionName='
adb shell am force-stop pt.adega.mobile
adb shell am start -W -n pt.adega.mobile/.MainActivity
adb logcat -b crash -d -t 100
```

- Exigir pt.adega.mobile, 4, 1.0-rc2, sem application-debuggable. Instalar por cima do 3 sem desinstalar nem limpar dados, mesmo que o 3 não abra. Repetir três arranques a frio e uma instalação limpa num segundo Android. Confirmar ausência de crash Kotlin/OkHttp e preservação de preferências, identidade e confiança.
- Sem IP em memória, permitir a rede local, testar arranque antes e depois do anúncio, nova pesquisa e IP manual. Verificar recusa de certificado inválido em ambiente isolado. Se o Android não vir o anúncio, comparar com outro cliente na mesma rede e verificar isolamento Wi-Fi e multicast.
- Abrir Lutris uma vez. Pedir de novo durante o arranque, já aberto, durante o fecho e com outra aplicação ativa. Conferir a mensagem na app, uma única instância e no máximo um POST por gesto. Simular indisponibilidade da ponte, confirmar leitura do estado sem novo lançamento e testar o rato com a mesma autorização.
- Deixar cinco minutos em repouso. Verificar heartbeats, foco, teclado, scroll e ausência de flashes. Testar escrita rápida com acentos, apagar, Enter, arrasto e toque durante sincronização. Comparar atraso visível e ordem das entradas antes e depois.
- Suspender e retomar, desligar e ligar Wi-Fi, repetir após mudança de IP e após expiração. Revogar o convidado e mudar o titular noutro dispositivo. Confirmar que nenhuma entrada antiga chega ao Acer e que só o titular autorizado controla. Sem Internet, confirmar funcionamento local e erro não bloqueante na consulta manual de atualizações.
- Registar modelo, Android, commits, SHA-256 do APK assinado, resultados e horas das falhas. Não partilhar credenciais ou registos integrais. Parar se qualquer cenário falhar. A publicação requer confirmação física e aprovação explícita do proprietário para o mesmo APK.

## Verificações efetuadas em ambiente de desenvolvimento

| Verificação | Resultado |
|---|---|
| Android JVM e Robolectric | 29 testes passaram, incluindo renovação com comparação de píxeis, foco, três minutos de tempo simulado, perda de confirmação, revogação e recuperação |
| Verificações Kotlin isoladas | 188 verificações passaram em 11 grupos |
| Core, integração e instalação | 220 + 83 + 8 testes Python passaram |
| ADEGA OS | 25 testes passaram em X11 virtual, incluindo estados de abertura simulados. 31 ficheiros validados pelo manifesto de origem |
| Gradle | assembleRelease sem assinatura, testDebugUnitTest, compileDebugAndroidTestKotlin e lintRelease concluídos. Lint registou 0 erros, 22 avisos e 2 sugestões |
| Android físico e Acer | Pendentes. Compilação dos testes instrumentados sem execução. Sem confirmação de arranque da release assinada, latência física ou reprodução do incidente real do Lutris |

Para repetir as verificações Gradle com o SDK 37 configurado, executar na raiz de Adega.

```bash
bash gradlew --max-workers=2 assembleRelease testDebugUnitTest compileDebugAndroidTestKotlin lintRelease
```
