# ADEGA RC8 · Instalação privada

Manual coordenado de ensaio privado. Não fazer merge nem publicar. Começa por ler a secção de reversão e confirmar que tens a versão Android anterior assinada. Reserva uma janela sem partidas. A atualização não requer alterações ao DNS, certificados, router, LightDM ou autostart.

![Lobby GTK](rc8/lobby.png)

## Percurso rápido

Na televisão, abre **Jogar → After Hours**. No Android associado e autenticado como proprietário, abre **Início → After Hours · Jogos → Criar ou gerir partida**. Escolhe o jogo e abre a sala. Para uma primeira experiência, usa Quiz, cinco rondas e filtros em Todas. Se a TV estiver em Início, prime F8 ou clica no convite. Durante um filme ou jogo externo, regressa primeiro ao menu.

Os convidados ligam-se à mesma rede e leem o QR. No Safari basta abrir o endereço local. No Android compatível também podem escolher Jogador e escrever o PIN. Cada pessoa escolhe uma alcunha diferente e uma mascote. Na gestão, escolhe **Jogar também** se quiseres responder. Confirma a lista e prime **Começar**. Podes retirar lugares no lobby, pausar uma fase cronometrada, retomar, saltar ou fechar. No pódio, Revanche mantém os lugares e as equipas, reinicia as pontuações e gera novo PIN. Passar não desconta pontos. Os desafios são voluntários.

Alternativa na TV, escolhe a configuração e confirma no painel do proprietário dentro de 45 segundos. O Remote Web em `https://adega-connect.duckdns.org:9445/` também tem gestão após autenticação OWNER. Usa apenas uma sessão de proprietário. Não substituas a sessão do comando pelo login web durante o jogo. O endereço dos jogadores é `https://adega-connect.duckdns.org:9445/after/`. A Vercel não intervém na partida.

## Revisões para instalar

Branch comum `feature/adega-rc8-experience`. O commit de documentação e capturas é posterior ao código instalável.

| Componente | Base | Revisão fixa |
|---|---|---|
| Android, Core e Remote Web | 7f3db0b | `811a6c0f1d53c613796272dc0513ec0a35cc4a8e` |
| ADEGA OS | 805bb88 | `5025de309f064bd26237dfbac3d4752b079d7f55` |
| Website, apenas revisão local | d9b88a1 | `c6b8016d02070f890cfa4c9fd5d5cc12305f0c46` |

A base física do serviço é a RC7 de `66ae3df` com o override 95. O commit 7f3db0b acrescentou documentação. O diretório efetivamente usado tem de coincidir com a árvore do serviço. O incremento mantém a instalação 90 que contém as bibliotecas. Não clones com histórico limitado.

## 1 · Windows PowerShell

Na conta Windows habitual, com Git autenticado, OpenSSH, JDK 21, SDK Android 37, Build Tools 36.0.0, platform-tools e Node 24. A rede externa só é necessária para obter os repositórios e dependências que ainda não estejam em cache. Executa cada bloco por ordem. Interrompe ao primeiro erro. Não partilhes chaves, certificados privados ou palavras-passe.

```powershell
$ErrorActionPreference = 'Stop'
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Falha no comando anterior" } }
$android = 'C:\Users\User\Documents\PRECIOSO\Code\Projetos_pessoais\ADEGA'
Set-Location $android
$dirty = git status --porcelain
Check-Exit
if ($dirty) { throw 'Guarda as alterações locais antes de mudar de revisão' }
$orig = git rev-parse HEAD
Check-Exit
$branch = 'feature/adega-rc8-experience'
git remote get-url origin
Check-Exit
# Confirma que origin é imperador1k/Adega
git fetch origin "refs/heads/$branch"
Check-Exit
git merge-base --is-ancestor 811a6c0f1d53c613796272dc0513ec0a35cc4a8e FETCH_HEAD
Check-Exit
git switch --detach 811a6c0f1d53c613796272dc0513ec0a35cc4a8e
Check-Exit
$root = Join-Path $HOME ('Adega-RC8-' + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory $root | Out-Null
Set-Location $root
git clone --branch $branch --single-branch https://github.com/imperador1k/Adega-Website.git
Check-Exit
git -C Adega-Website switch --detach c6b8016d02070f890cfa4c9fd5d5cc12305f0c46
Check-Exit
Set-Location "$root\Adega-Website"
npm.cmd ci
Check-Exit
npm.cmd run build
Check-Exit
node --test release.test.mjs
Check-Exit
Set-Location $android
if (!(Get-Command java -ErrorAction SilentlyContinue)) { $env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr' }
if (!$env:ANDROID_HOME) { $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk" }
$bt = "$env:ANDROID_HOME\build-tools\36.0.0"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
.\gradlew.bat testDebugUnitTest assembleDebug lintDebug assembleRelease compileDebugAndroidTestKotlin
Check-Exit
$apk = "$android\app\build\outputs\apk\release\app-release-unsigned.apk"
& "$bt\aapt.exe" dump badging $apk | Select-Object -First 1
& $adb devices
& $adb shell dumpsys package pt.adega.mobile | Select-String 'versionCode=|versionName='
```

Confirma pt.adega.mobile, 1.0-rc8 e código 10 no ficheiro. Se no dispositivo já estiver a circular outro APK com código 10 ou superior, não o substituas por este candidato. A verificação das branches encontrou 9 como máximo anterior. O único APK da distribuição consultada no repositório do site continua com o código 3.

### Assinar localmente

O ficheiro de destino fica fora dos clones. Confirma a impressão digital com a referência de distribuição já validada pelo proprietário. As palavras-passe são pedidas interativamente pelo apksigner.

```powershell
$store = 'C:\ADEGA-Keys\adega-release'
$aliasName = Read-Host 'Alias de distribuição'
$aligned = "$root\rc8-alinhado.apk"
$signed = "$root\adega-remote-10-privado.apk"
if ((Test-Path $signed) -or (Test-Path $aligned)) { throw 'Usa um diretório de saída novo' }
& "$bt\zipalign.exe" -P 16 4 $apk $aligned
Check-Exit
& "$bt\apksigner.bat" sign --ks $store --ks-key-alias $aliasName --out $signed $aligned
Check-Exit
$report = & "$bt\apksigner.bat" verify --verbose --print-certs $signed
Check-Exit
$report
$pin = (Get-Content "$root\Adega-Website\distribution-cert.sha256" -Raw).Trim()
if ($pin -notmatch '^[a-fA-F0-9]{64}$' -or !($report -match "^Signer #1 certificate SHA-256 digest: $pin$")) { throw 'Certificado diferente do esperado' }
& "$bt\zipalign.exe" -c -P 16 4 $signed
Check-Exit
Get-FileHash $signed -Algorithm SHA256
$acer = Read-Host 'IPv4 privado atual do Acer'
ssh -t "imperador1k@$acer"
```

Verifica a impressão digital SSH conhecida do Acer. Os comandos seguintes correm na conta pessoal do Arch Linux. Não precisas de copiar o APK para o Acer.

## 2 · Arch Linux por SSH

Mantém um teclado físico acessível. Os comandos pressupõem Git com acesso de leitura privado já configurado. Não uses tokens nos URLs. Fecha qualquer sala, mesmo no pódio, e não cries outras durante a intervenção.

```bash
test "$(id -un)" = imperador1k &&
mkdir "$HOME/adega-rc8" &&
cd "$HOME/adega-rc8" &&
git clone --branch feature/adega-rc8-experience --single-branch https://github.com/imperador1k/Adega.git &&
git clone --branch feature/adega-rc8-experience --single-branch https://github.com/imperador1k/ADEGA-OS.git &&
git -C Adega switch --detach 811a6c0f1d53c613796272dc0513ec0a35cc4a8e &&
git -C ADEGA-OS switch --detach 5025de309f064bd26237dfbac3d4752b079d7f55
```

### Diagnóstico antes de alterar o sistema

```bash
cd "$HOME/adega-rc8/Adega" &&
command -v git python ip curl flock qrencode sha256sum tar nmcli pactl paplay busctl loginctl xrandr xset pkaction &&
systemctl is-active NetworkManager && systemctl is-active polkit && systemctl is-active systemd-logind &&
systemctl --user is-active adega-kiosk-core && systemctl --user is-active adega-kiosk-tls && systemctl --user is-active adega-discovery && systemctl --user is-active adega-remote-web &&
python -B -m deployment.party_diagnose &&
systemctl --user is-active adega-remote-web.service &&
systemctl --user show -p WorkingDirectory adega-remote-web.service &&
getent ahosts adega-connect.duckdns.org &&
bash deployment/rc8.sh check &&
cd ../ADEGA-OS &&
python -I -B scripts/deploy.py source &&
python -I -B scripts/rc8_report.py &&
sudo /usr/bin/python -I -B scripts/rc8_policy.py check &&
sudo /usr/bin/python -I -B scripts/system_experience.py check
```

Confirma que o DNS aponta apenas para o Acer e que a origem da TV valida 43 ficheiros. O instalador web exige o serviço atual operacional, endereço privado, HTTPS válido, sala fechada, base SQLite íntegra, unidade original, ficheiros anteriores verificados e nenhuma alteração pendente no clone. Não instales na presença de outro override que mude o diretório do serviço.

### Âmbito da política

Revê agora `cat scripts/48-adega-rc8.rules`. Só se aplica ao utilizador adega-kiosk local ativo em seat0. Qualquer processo dessa sessão pode invocar as ações permitidas. O teste de X11 e a confirmação pertencem à interface. As variantes multiple-sessions permitem desligar também com SSH aberto. Não há exceção para ignorar inibidores. Não modifica perfis de sistema nem concede sudo. A ligação Wi-Fi pode interromper SSH. Não testes a rede sem acesso físico.

### Atualizar

Na televisão escolhe **Definições → Energia → Terminar sessão ADEGA**. Em SSH confirma exatamente esse pedido com `CONFIRMO` dentro de dois minutos.

```bash
sudo -k /usr/bin/python -I -B /opt/adega-kiosk-pilot/adega_ui/approval.py
pgrep -a -u adega-kiosk
```

Espera que pgrep deixe de mostrar processos. Se a sessão reiniciar sozinha, para e reserva uma janela de manutenção. Não alteres o LightDM. O serviço web é autónomo e deve continuar disponível. Executa apenas com os dois controlos anteriores aprovados.

```bash
cd "$HOME/adega-rc8/Adega" &&
bash deployment/rc8.sh install &&
bash deployment/rc8.sh verify &&
cd ../ADEGA-OS &&
test -z "$(git status --porcelain)" &&
sudo /usr/bin/python -I -B scripts/system_experience.py install &&
sudo /usr/bin/python -I -B scripts/rc8_policy.py install &&
sudo /usr/bin/python -I -B scripts/rc8_policy.py verify &&
sudo /usr/bin/python -I -B scripts/system_experience.py verify
```

O incremento web cria `~/.local/share/adega-rc8`, guarda previous.conf e before.sqlite3 quando há base, e instala apenas 96-adega-rc8.conf. Mantém 90 e 95. A TV guarda originais em `/opt/adega-kiosk-pilot/.rc8-backup`. Não há alteração ao esquema da base de dados. A política nova é independente. Lê antes de instalar com `cat scripts/48-adega-rc8.rules`. O programa verifica o hash, exige uma pasta protegida e recusa substituir uma regra existente. O Polkit monitoriza o diretório. Confirma os privilégios com a sessão gráfica ativa. Se a política falhar, reverte apenas as fases concluídas.

Volta a entrar na sessão gráfica normal e verifica os serviços.

```bash
cd "$HOME/adega-rc8/Adega" &&
bash deployment/rc8.sh verify &&
curl --noproxy '*' -fsS --max-time 6 https://adega-connect.duckdns.org:9445/after/ >/dev/null &&
curl --noproxy '*' -fsS --max-time 6 https://adega-connect.duckdns.org:9445/api/party/catalog | python -c 'import json,sys; v=json.load(sys.stdin); assert v.get("protocol")==8 and len(v["games"])==12; print("RC8 OK")'
systemctl --user is-active adega-kiosk-core && systemctl --user is-active adega-kiosk-tls && systemctl --user is-active adega-discovery && systemctl --user is-active adega-remote-web
exit
```

### Instalar para teste privado no Android

De volta ao PowerShell, com um único dispositivo autorizado ligado e uma versão anterior de código inferior assinada com a mesma chave, executa o seguinte.

```powershell
& $adb install -r $signed
Check-Exit
& $adb shell dumpsys package pt.adega.mobile | Select-String 'versionCode=|versionName='
& $adb shell monkey -p pt.adega.mobile -c android.intent.category.LAUNCHER 1
```

Não desinstales a app para resolver um erro de assinatura. Não alteres o manifesto nem o APK no site.

## 3 · Reversão

Fecha a sala e sai da sessão ADEGA com a aprovação indicada acima. Entra novamente com `ssh -t "imperador1k@$acer"`. Reverte apenas os incrementos efetivamente instalados e verificados. Se só o incremento web entrou, executa apenas o último bloco Bash. Se instalaste a política, retira-a primeiro. A regra só é removida se o conteúdo e o proprietário corresponderem. Se o instalador já repôs a base após uma falha, usa check para confirmar.

```bash
cd "$HOME/adega-rc8/ADEGA-OS" &&
sudo /usr/bin/python -I -B scripts/rc8_policy.py verify &&
sudo /usr/bin/python -I -B scripts/rc8_policy.py rollback
```

```bash
cd "$HOME/adega-rc8/ADEGA-OS" &&
sudo /usr/bin/python -I -B scripts/system_experience.py rollback &&
sudo /usr/bin/python -I -B scripts/system_experience.py check
```

```bash
cd "$HOME/adega-rc8/Adega" &&
bash deployment/rc8.sh rollback &&
bash deployment/rc8.sh check
```

A reversão retira o override 96, reinicia o serviço anterior e conserva a cópia nova num diretório com sufixo disabled e data. Mantém os resultados atuais. Não restaures o SQLite por cima de partidas posteriores. Se algum hash divergir, conserva as duas árvores e investiga antes de avançar. A reversão Android segura requer compilar o código anterior com um versionCode superior ao instalado e a mesma assinatura. Não uses downgrade forçado, limpeza de dados ou desinstalação. Para regressar à revisão de desenvolvimento no PowerShell usa `Set-Location $android` e `git switch --detach $orig` com a árvore limpa. O site não necessita de reversão em produção.

### Recuperação de uma instalação interrompida

Verifica primeiro `systemctl --user show -p WorkingDirectory adega-remote-web` e a presença de 96. Se o processo parou antes de publicar 96 e 95 continua ativo, usa `systemctl --user daemon-reload && systemctl --user start adega-remote-web` e confirma o estado anterior. Com 96 presente e a árvore íntegra usa o rollback acima. Uma falha de ativação desencadeia tentativa de regresso automático. Se o Web não responder, não faças reinstalações em cima das cópias. A base privada reside em `~/.local/state/adega-after-hours/party.sqlite3`. O backup SQLite inclui dados privados, mantém-no no Acer. Se faltar algum ficheiro da cópia GTK ou houver uma divergência inesperada, interrompe e compara com o commit base antes de qualquer escrita. Não reconstruas hashes para contornar a verificação.

### Ensaio físico obrigatório

No Perfil confirma a sessão anterior. Testa comando, teclado e uma só ação ao voltar do bloqueio. Abre After Hours, escolhe a partida rápida, confirma o QR em Android e Safari, pausa e retoma. Confirma a entrada de outro jogador, a passagem de ronda e a revanche. Encerra a sala. Testa os diálogos com Cancelar, a rede com teclado local disponível e o regresso HDMI. Só o proprietário decide testar um encerramento real. Anota duração, versão e códigos de falha. Não publiques antes de validar.
