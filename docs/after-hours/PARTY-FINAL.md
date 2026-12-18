# ADEGA After Hours · RC7

Manual coordenado de ensaio privado. Não fazer merge nem publicar. Começa por ler a secção de reversão e confirmar que tens a versão Android anterior assinada. Reserva uma janela sem partidas. A atualização não requer alterações ao DNS, certificados, router, LightDM ou autostart.

![Lobby GTK](party-final/lobby.png)

## Percurso rápido

Na televisão, abre **Jogar → After Hours**. No Android associado e autenticado como proprietário, abre **Início → After Hours · Jogos → Anfitrião · Criar ou gerir sala**. Escolhe o jogo e abre a sala. Para uma primeira experiência, usa Quiz, cinco rondas e filtros em Todas. Se a TV estiver em Início, prime F8 ou clica no convite. Durante um filme ou jogo externo, regressa primeiro ao menu.

Os convidados ligam-se à mesma rede e leem o QR. No Safari basta abrir o endereço local. No Android compatível também podem escolher Jogador e escrever o PIN. Cada pessoa escolhe uma alcunha diferente e uma mascote. Na gestão, escolhe **Jogar também** se quiseres responder. Confirma a lista e prime **Começar**. Podes retirar lugares no lobby, pausar uma fase cronometrada, retomar, saltar ou fechar. No pódio, Revanche mantém os lugares e as equipas, reinicia as pontuações e gera novo PIN. Passar não desconta pontos. Os desafios são voluntários.

Alternativa na TV, escolhe a configuração e confirma no painel do proprietário dentro de 45 segundos. O Remote Web em `https://adega-connect.duckdns.org:9445/` também tem gestão após autenticação OWNER. Usa apenas uma sessão de proprietário. Não substituas a sessão do comando pelo login web durante o jogo. O endereço dos jogadores é `https://adega-connect.duckdns.org:9445/after/`. A Vercel não intervém na partida.

## Revisões para instalar

Branch comum `feature/adega-party-final`. O commit de documentação e capturas é posterior ao código instalável.

| Componente | Base | Revisão fixa |
|---|---|---|
| Android, Core e Remote Web | c575e09 | `66ae3df0a1488e7c168221372b48575b71455a5e` |
| ADEGA OS | 02cd3fa | `805bb88533dc1de066f276e6e48fd91569b1d3b3` |
| Website, apenas revisão local | f5913b4 | `d9b88a14b9d86a5a1a055819eb5cc879f02eadb4` |

O serviço web tem de estar na integração 90-party-integration da revisão 15a5a77 ou c575e09, com a mesma árvore de serviços. A TV aceita a base System Experience 02cd3fa ou 6374de1 e a integração c285a73. Nessa base anterior inclui também o incremento de sistema. Se os ficheiros não corresponderem, para. Não forces um manifesto novo. Para instalações anteriores à integração 90, aplica primeiro o manual INTEGRACAO.md da revisão c575e09 com as revisões aí fixadas.

## 1 · Windows PowerShell

Numa pasta nova, com Git autenticado, OpenSSH, JDK 21, SDK Android 37, Build Tools 37.0.0, platform-tools e Node 24. A rede externa só é necessária para obter os repositórios e dependências que ainda não estejam em cache. Executa cada bloco por ordem. Interrompe ao primeiro erro. Não partilhes chaves, certificados privados ou palavras-passe.

```powershell
$ErrorActionPreference = 'Stop'
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Falha no comando anterior" } }
$root = Join-Path $HOME 'Adega-RC7'
New-Item -ItemType Directory $root | Out-Null
Set-Location $root
$branch = 'feature/adega-party-final'
git clone --branch $branch --single-branch https://github.com/imperador1k/Adega.git
Check-Exit
git clone --branch $branch --single-branch https://github.com/imperador1k/Adega-Website.git
Check-Exit
git -C Adega switch --detach 66ae3df0a1488e7c168221372b48575b71455a5e
Check-Exit
git -C Adega-Website switch --detach d9b88a14b9d86a5a1a055819eb5cc879f02eadb4
Check-Exit
Set-Location "$root\Adega-Website"
npm.cmd ci
Check-Exit
npm.cmd run build
Check-Exit
node --test release.test.mjs
Check-Exit
Set-Location "$root\Adega"
if (!$env:ANDROID_HOME) { $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk" }
$bt = "$env:ANDROID_HOME\build-tools\37.0.0"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
.\gradlew.bat testDebugUnitTest assembleRelease compileDebugAndroidTestKotlin
Check-Exit
$apk = "$root\Adega\app\build\outputs\apk\release\app-release-unsigned.apk"
& "$bt\aapt.exe" dump badging $apk | Select-Object -First 1
& $adb devices
& $adb shell dumpsys package pt.adega.mobile | Select-String 'versionCode=|versionName='
```

Confirma pt.adega.mobile, 1.0-rc7 e código 9 no ficheiro. Se no dispositivo já estiver a circular outro APK com código 9 ou superior, não o substituas por este candidato. A verificação das branches encontrou 8 como máximo anterior. O único APK da distribuição consultada no repositório do site continua com o código 3.

### Assinar localmente

O ficheiro de destino fica fora dos clones. Confirma a impressão digital com a referência de distribuição já validada pelo proprietário. As palavras-passe são pedidas interativamente pelo apksigner.

```powershell
$store = Read-Host 'Caminho local do keystore oficial'
$aliasName = Read-Host 'Alias de distribuição'
$aligned = "$root\rc7-alinhado.apk"
$signed = "$root\adega-remote-9-privado.apk"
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
mkdir "$HOME/adega-rc7" &&
cd "$HOME/adega-rc7" &&
git clone --branch feature/adega-party-final --single-branch https://github.com/imperador1k/Adega.git &&
git clone --branch feature/adega-party-final --single-branch https://github.com/imperador1k/ADEGA-OS.git &&
git -C Adega switch --detach 66ae3df0a1488e7c168221372b48575b71455a5e &&
git -C ADEGA-OS switch --detach 805bb88533dc1de066f276e6e48fd91569b1d3b3
```

### Diagnóstico antes de alterar o sistema

```bash
cd "$HOME/adega-rc7/Adega" &&
command -v git python ip curl flock qrencode sha256sum tar nmcli pactl &&
systemctl --user is-active adega-remote-web.service &&
systemctl --user show -p WorkingDirectory adega-remote-web.service &&
getent ahosts adega-connect.duckdns.org &&
bash deployment/party-final.sh check &&
cd ../ADEGA-OS &&
python -I -B scripts/deploy.py source &&
sudo /usr/bin/python -I -B scripts/system_experience.py check
```

Confirma que o DNS aponta apenas para o Acer e que a origem da TV valida 42 ficheiros. O instalador web exige o serviço atual operacional, endereço privado, HTTPS válido, sala fechada, base SQLite íntegra, unidade original, ficheiros anteriores verificados e nenhuma alteração pendente no clone. Não instales na presença de outro override que mude o diretório do serviço.

### Atualizar

Na televisão escolhe **Definições → Energia → Terminar sessão ADEGA**. Em SSH confirma exatamente esse pedido com `CONFIRMO` dentro de dois minutos.

```bash
sudo -k /usr/bin/python -I -B /opt/adega-kiosk-pilot/adega_ui/approval.py
pgrep -a -u adega-kiosk
```

Espera que pgrep deixe de mostrar processos. Se a sessão reiniciar sozinha, para e reserva uma janela de manutenção. Não alteres o LightDM. O serviço web é autónomo e deve continuar disponível. Executa apenas com os dois controlos anteriores aprovados.

```bash
cd "$HOME/adega-rc7/Adega" &&
bash deployment/party-final.sh install &&
bash deployment/party-final.sh verify &&
cd ../ADEGA-OS &&
test -z "$(git status --porcelain)" &&
sudo /usr/bin/python -I -B scripts/system_experience.py install &&
sudo /usr/bin/python -I -B scripts/system_experience.py verify
```

O incremento web reutiliza as bibliotecas do diretório anterior, cria `~/.local/share/adega-party-final`, copia a configuração anterior e guarda `before.sqlite3` se a base existir. Acrescenta só o override 95-party-final.conf. Não apagues a integração 90. Não há migração destrutiva. A TV guarda originais em `/opt/adega-kiosk-pilot/.party-final-backup`. Na base System Experience só são substituídos screen.py e afterhours.py. Se um dos passos falhar, verifica o estado de ambos antes de reverter o que chegou a ser instalado.

Volta a entrar na sessão gráfica normal e verifica os serviços.

```bash
cd "$HOME/adega-rc7/Adega" &&
bash deployment/party-final.sh verify &&
curl --noproxy '*' -fsS --max-time 6 https://adega-connect.duckdns.org:9445/after/ >/dev/null &&
curl --noproxy '*' -fsS --max-time 6 https://adega-connect.duckdns.org:9445/api/party/catalog | python -c 'import json,sys; print(len(json.load(sys.stdin)["games"]), "modos")'
systemctl --user is-active adega-kiosk-core adega-kiosk-tls adega-discovery adega-remote-web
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

Fecha a sala e sai da sessão ADEGA com a aprovação indicada acima. Entra novamente com `ssh -t "imperador1k@$acer"`. Reverte apenas os incrementos efetivamente instalados e verificados. Se só o incremento web entrou, executa apenas o segundo bloco. Se o instalador já repôs a base após uma falha, usa check para confirmar.

```bash
cd "$HOME/adega-rc7/ADEGA-OS" &&
sudo /usr/bin/python -I -B scripts/system_experience.py rollback &&
sudo /usr/bin/python -I -B scripts/system_experience.py check
```

```bash
cd "$HOME/adega-rc7/Adega" &&
bash deployment/party-final.sh rollback &&
bash deployment/party-final.sh check
```

A reversão retira o override 95, reinicia o serviço anterior e arquiva a cópia nova. Mantém os resultados atuais. Não restaures o SQLite por cima de partidas posteriores. Se algum hash divergir, conserva as duas árvores e investiga antes de avançar. A reversão Android segura requer compilar o código anterior com um versionCode superior ao instalado e a mesma assinatura. Não uses downgrade forçado, limpeza de dados ou desinstalação. O site não necessita de reversão em produção.

## 4 · Auditoria e decisões

- **Autorização.** A gestão e o QR de jogador já existiam parcialmente. Mantive a sessão Core do OWNER e separei a credencial temporária de jogador. A TV não recebe credenciais. Os seus pedidos são propostas com prazo e identificador de utilização única. Os comandos verificam sala, fase e proprietário no servidor. Remover alguém durante uma ronda alteraria os índices de voto e os papéis, por isso só é permitido no lobby. O QR transporta apenas a origem de jogo e o PIN de seis algarismos no fragmento.
- **Partida.** Já existiam 12 modos e 193 conteúdos JSON. Todos os modos têm conteúdo na intensidade inicial. Os filtros podem esgotar um subconjunto. O temporizador configurável afeta resposta, escrita e voto. As fases especiais mantêm a duração original. A pausa congela o prazo sem perder respostas e a retoma rejeita pedidos da fase anterior. A revanche usa outra chave no histórico, mantém a sala e respeita a expiração original de quatro horas.
- **TV.** O menu consulta o servidor a cada seis segundos quando está livre no Início. Não muda de aplicação, não acorda uma sessão externa e não pede o PIN ao proprietário. O lobby aberto acompanha o servidor automaticamente. Foram mantidos sons com silêncio, animações reduzidas, temporizador, resultados, pódio e definições de sistema. Em grupos grandes pode ser necessário deslocar a lista.
- **Recuperação.** O Safari conserva o bilhete em sessionStorage no mesmo separador. A retoma tenta recuperar o estado, encerra o socket antigo e reabre WSS sem repetir a resposta. Fechar o separador, limpar o armazenamento ou perder o processo Android pode obrigar a nova entrada. O Android associado usa o IP validado, com nome TLS público fixo. O proprietário consulta o seu lugar adicional quando muda a fase. O limite é 24 inscrições, com até 32 ligações WSS no processo. A lista indica inscrições, não presença física contínua. Um reinício recupera a sala em espera, sem respostas nem segredos persistidos da ronda interrompida.
- **Distribuição.** O site já continha os 12 jogos. O guia distingue Android, iPhone e anfitrião. A branch desativa o deploy Git da Vercel para si própria. Não foi alterado o APK anterior nem o manifesto. Mantém o procedimento de PUBLICACAO.md apenas para uma versão assinada e autorizada.

## 5 · Evidência dos ensaios

| Ambiente isolado | Resultado |
|---|---|
| Android | 37 testes JVM passaram, incluindo Compose em Robolectric API 35. Compilação release sem assinatura e compilação dos testes instrumentados concluídas. Identificador e versão lidos com aapt. |
| Core | 220 testes em backend/tests e 110 em tests passaram. Incluem permissões, comunicação, controlo e jogo. |
| GTK 3, Xvfb e Xfwm4 | 61 testes passaram em cada tamanho, 1280 × 720, 1366 × 768 e 1920 × 1080. A espera pelo gestor de janelas foi alargada no lançador de testes após falhas no arranque virtual. |
| Website | TypeScript e Vite concluídos. Dois testes de distribuição passaram. Chromium percorreu os 12 jogos e os três guias a 320, 390 e 1366 px, sem largura horizontal excedente. |
| Instalação | Incremento GTK e reversão em árvores reais extraídas das duas bases. Script web sobre uma instalação temporária com Git, SQLite, cópia, SHA-256 e reversão reais. Conta, ip, systemctl e curl simulados. A modificação deliberada de app.js bloqueou verify. |

O painel Compose de proprietário correu em Robolectric contra Core e Party Engine locais através de um adaptador de teste em Python com HTTPS validado. Criou sala, entrou como Miguel, começou, pausou e retomou. A autenticação inicial foi criada pela bancada. O teste não percorre o transporte OkHttp de produção nem a câmara. ZXing leu os QR das capturas GTK e Android e confirmou o formato do endereço e PIN.

Num ensaio separado, o cliente Python da TV propôs criação e início. O proprietário aprovou pela API, o Chromium móvel entrou pelo endereço com o PIN no fragmento, respondeu e recuperou após alternar o estado de rede e recarregar a página. O cliente da TV observou o resultado e o pódio. O painel web autenticado também abriu uma sala. Usaram-se serviços reais em loopback, confiança temporária no certificado de teste, endereços de teste e saúde simulada da ponte X11. Não houve um ensaio simultâneo dos três dispositivos físicos.

### Carga e rede

Core, Remote Web, SQLite temporário, HTTPS e WSS reais. Jogadores automatizados. A repetição abaixo restringiu as chamadas Python de ligação e resolução ao loopback através de um audit hook. Os atrasos foram introduzidos na aplicação cliente, metade antes e metade depois de cada pedido REST. Não são medições de latência Wi-Fi nem perturbação dos pacotes WSS.

| Jogadores | Atraso REST adicional | Duração do ensaio | Pico RSS acumulado |
|---:|---:|---:|---:|
| 4 | 50 ms | 3,67 s | 48,1 MiB |
| 8 | 100 ms | 4,79 s | 59,2 MiB |
| 12 | 150 ms | 6,37 s | 72,6 MiB |
| 20 | 200 ms | 7,97 s | 87,3 MiB |

Todos passaram. Incluídos PIN inválido, proposta remota recusada, aprovação sem autorização e repetida, remoção, revogação do bilhete, pausa, resposta recusada em pausa, retoma, respostas simultâneas, quebra e recuperação WSS, ranking, pódio, revanche, encerramento, reinício e revogação da sessão. O RSS é do processo de laboratório com servidor e geradores de carga. As fases foram avançadas sem esperas humanas. Os tempos não medem o objetivo de começar em menos de um minuto.

Para repetir os testes de transporte num Linux de desenvolvimento isolado com as dependências Python do projeto, Flask, wsproto, h11, websockets 16, OpenSSL, SDK Android e JDK 21, executa a partir do clone Adega. Não executar no Acer operacional. As portas de loopback 8766, 9445 e as de simulação têm de estar livres.

```bash
python3 -B -m afterhours.manage validate
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s backend/tests
python3 -B -m afterhours.simulate
ADEGA_LOOPBACK_PYTHON="$(command -v python3)" bash gradlew --rerun-tasks testDebugUnitTest --tests '*PartyLoopbackTest'
```

O teste de integração Android é opcional e fica ignorado sem a variável de ambiente. A simulação normal conserva a utilização de localhost e não instala restrições globais de rede.

### Galeria

As capturas pertencem a sessões independentes e os PIN já não são utilizáveis. O GTK usou estados de teste, o Compose correu com o adaptador de loopback e o browser foi Chromium. Não são capturas de um iPhone ou do Acer.

- [Criar no Android](party-final/live-create.png) · [Sala Android](party-final/live-room.png)
- [Lobby da TV](party-final/lobby.png) · [Pergunta](party-final/answer.png) · [Pausa](party-final/paused.png) · [Pódio](party-final/podium.png)
- [Entrada móvel](party-final/join.png) · [Resposta móvel](party-final/question.png) · [Gestão web](party-final/host.png)
- [Portal móvel](party-final/site-390.png) · [Portal desktop](party-final/site-1366.png)

## 6 · Aceitação no local

1. Cronometra do menu ao início da primeira ronda com quatro pessoas. Confirma o convite, a leitura do QR à distância e a entrada por PIN.
2. Usa o APK release assinado sobre a versão instalada. Confirma identidade, preferências, sessão de confiança, comando, regresso do segundo plano e gestão enquanto jogas. Não inicies uma segunda sessão OWNER.
3. No iPhone, testa Câmara, Safari, teclado, voto, submissão, bloqueio, regresso e reconexão na mesma aba. Confirma a resolução local nos dois telefones.
4. Num período sem WAN, mantendo Wi-Fi, DNS e HTTPS locais operacionais, confirma respostas, votação e pódio. Não é necessário modificar o router para instalar. Observa memória com `free -h` e carga com `top`. O limite de 2 GB não foi ensaiado no Acer.
5. Testa criação na TV, rejeição e aprovação, remoção no lobby, pausa, retoma, salto, revanche, encerramento e nova sala. Confirma Wi-Fi, bateria, som, energia e ausência de interrupções num filme. Valida a manutenção e a reversão antes de qualquer distribuição.

O PowerShell, a assinatura privada, o equipamento, o arranque automático, os serviços systemd reais e a Vercel de produção não foram executados nesta intervenção. O lançamento permanece condicionado a estes testes físicos e à aprovação do proprietário.
