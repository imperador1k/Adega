# ADEGA · Integração do After Hours

Guia único de manutenção e aceitação. Candidato de ensaio. Não distribuir o APK nem publicar o website antes da aprovação do proprietário e da validação física. Reservar uma janela sem convívio ativo. Usar SSH pela conta de manutenção e manter a sessão aberta até concluir as verificações.

## Revisões fixadas

Branch nos três repositórios `feature/adega-final-integration`. As revisões seguintes contêm o código de instalação. A documentação é posterior e está no topo da branch.

| Repositório | Base | Revisão a instalar ou compilar |
|---|---|---|
| Adega | 34a732f Remote Web → 542a06a After Hours → 9edd320 RC5, código 7 | `15a5a778510b596d9090b5e2736af565da204965` |
| ADEGA-OS | d507f62 iOS → 5a7d22c After Hours | `c285a7391f8aa51127f7378af44771224b9cd328` |
| Adega-Website | 1c16826 iOS → b0ff280 After Hours | `f5913b497e4cc0dbafc92125d38f2b24831e5ca0` |

As mains consultadas, df83344, defcbdc e 838822e respetivamente, não reúnem estes componentes. O pacote opcional e8f16e5 continua separado. Mantêm-se o catálogo de 193 fichas, a validação JSON e a importação existente. O manifesto da branch do site ainda refere a versão 3. O site não é necessário para jogar.

## Auditoria e prioridades

**P0 · Ligação.** O comando Android valida adega.home.arpa na porta 9443 com CA própria. O jogo usa a porta 9445 com certificado público e outra identidade. O supervisor ativo pode estar à espera de IP ou certificado, e o Remote Web pode responder com o jogo desativado. A RC5 dependia da resolução de adega-connect.duckdns.org mesmo depois de o comando validar o Acer. A TV não oferecia criação de partidas. Não foi possível determinar qual destas condições ocorreu no Acer sem as leituras da rede real.

O Android agora resolve o nome público para o IP privado associado pelo cliente, conservando SNI, verificação do nome e cadeia pública. Só o destino HTTPS fixo é utilizado. Sem associação, o jogador tem o cliente web da RC5 e precisa de DNS. O proprietário usa a sessão nativa, sem entrar outra vez no browser. Uma segunda autenticação web pode substituir a sessão Android. Usar um único painel de gestão. O Safari precisa de DNS correto e certificado válido, inclusive em rede sem acesso à Internet. Nunca instalar certificados privados para este percurso.

**P0 · Autorizações.** A TV só pode propor uma ação por vez via POST `/api/party/tv`, a partir do endereço local do próprio serviço. A origem por IP limita a proposta e não prova autoridade. A gestão recebe proposal e proposalData na leitura de estado. Apenas o OWNER autenticado pode aprovar ou rejeitar o identificador de uso único via `/api/party/host` com command approve ou reject e proposal. O servidor usa os parâmetros guardados, verifica a conta em auth/me, a sala e a fase. O pedido expira em 45 s, ao mudar de fase ou no reinício. O kiosk nunca recebe o Bearer. Não colocar a aplicação atrás de um proxy. A sessão de jogo não dá acesso a comandos, teclado ou funções administrativas.

**P1 · Continuidade e recursos.** O cliente web recupera estado após recarregar ou regressar à aba e ignora confirmações antigas. O Android associado usa REST sequencial aproximadamente a cada 900 ms em primeiro plano e abranda nas falhas. A TV consulta a cada 850 ms. Safari e WebView usam HTTPS para ações e WSS para estados. O canal de jogo não altera o heartbeat do comando. O servidor Flask/Werkzeug em modo piloto continua a usar uma thread por ligação WSS. Medir carga contínua no i3 antes de uso permanente. Os pedidos de leitura podem ter atraso visível em desafios curtos. Manter a janela aberta. Fechar, rodar ou destruir o processo pode perder a sessão de jogador. A lista de participantes mostra lugares inscritos e pode manter um aparelho desligado. Um reinício recupera a sala em espera e consome a ronda interrompida. Não reenviar uma ação sem consultar o estado.

**P2 · Menu e convívio.** Kodi e Kodi Música executam o mesmo programa. Se a biblioteca local tiver utilidade, manter Kodi em Ver e experimentar mais tarde retirar o atalho repetido em Ouvir, com Spotify e rádio em primeiro plano. VLC cobre a reprodução de ficheiros avulsos. Manter After Hours como primeiro cartão em Jogar e avaliar outro acesso em Festa após o ensaio. Não remover aplicações nem alterar arranque ou permissões. O inventário físico depende do comando abaixo. Uma variante de papel com pontuação manual é viável com uma folha por equipa, revelação controlada e correções auditáveis pelo proprietário. Não foi implementada. Por agora, usar papel como apoio e contabilizar fora da aplicação. Os desafios são voluntários. Passar ou saltar não desconta pontos. Aceitar alternativas sem álcool e não obrigar ninguém a responder.

## 1. Windows · Preparação

No PowerShell com Git, OpenSSH, Android Studio, SDK 37 e JDK compatível com o projeto, executar numa pasta nova. Confirmar a identidade SSH do Acer com a referência já conhecida. Reservar o acesso aos repositórios privados sem colocar tokens nos comandos.

```powershell
$Acer = Read-Host "IPv4 privado do Acer"
ssh "imperador1k@$Acer"
```

## 2. Arch Linux · Diagnóstico antes de instalar

Os comandos seguintes são executados na shell SSH. Não usar sudo para o serviço web. Confirmar que o utilizador é imperador1k. A base necessária é o Remote Web autónomo em ~/adega-web-remote, com a unidade existente e o Python de ~/adega-pilot-v06. Fechar qualquer sala anterior. Se o serviço base faltar ou os hashes divergirem, parar e identificar a revisão instalada. Não copiar ficheiros à força.

```bash
id -un
date -Is
df -h "$HOME" /opt
free -h
command -v python git qrencode paplay curl openssl ip
for app in kodi spotify vlc steam lutris retroarch firefox; do command -v "$app" || echo "$app ausente do PATH"; done
systemctl --user is-active adega-remote-web adega-kiosk-core adega-kiosk-tls adega-discovery
systemctl --user show adega-remote-web -p WorkingDirectory -p DropInPaths
ss -ltn 'sport = :9445'
openssl x509 -in ~/.adega-web-tls/fullchain.pem -noout -dates -checkhost adega-connect.duckdns.org
git clone --branch feature/adega-final-integration --single-branch https://github.com/imperador1k/Adega.git ~/integracao-remote
git clone --branch feature/adega-final-integration --single-branch https://github.com/imperador1k/ADEGA-OS.git ~/integracao-tv
cd ~/integracao-remote &&
git switch --detach 15a5a778510b596d9090b5e2736af565da204965 &&
git diff --stat 9edd320 HEAD
bash deployment/after-hours.sh diagnose
```

O diagnóstico consulta a porta 9445 diretamente no IPv4 privado, validando TLS com o nome público. Compara ainda a resolução DNS do Acer. Não imprime PIN, credenciais ou respostas completas.

| Sinal | Interpretação e ação |
|---|---|
| Sem rota inequívoca | Confirmar interface ativa e rota por omissão. Evitar duas rotas de igual prioridade |
| Ligação recusada ou timeout | Confirmar endereço de escuta, supervisor e ficheiros TLS. Rever localmente `journalctl --user -u adega-remote-web -n 40 --no-pager` |
| Erro de certificado | Verificar data, validade, cadeia e nome. Não usar -k nem ignorar avisos |
| Web base ativa, mas /after/ e catalog devolvem 404 | Motor opcional ausente ou desligado. É uma condição possível antes da primeira instalação |
| screen devolve 403 | Confirmar que o IP de saída do Acer é o mesmo a que o serviço está ligado |
| DNS falso, HTTPS direto funciona | Rever o DNS local para o IPv4 privado do Acer e o isolamento Wi-Fi. Testar no iPhone. Não modificar DuckDNS nem abrir portas WAN |
| PIN recusado | Confirmar que a sala está em espera e o PIN é o atual. Não confundir o QR de ligação geral com o QR de jogo |

Executar as duas verificações e confirmar o sucesso de ambas. O segundo comando de verificação exige a conta de manutenção com sudo, nunca adega-kiosk.

```bash
cd ~/integracao-remote &&
bash deployment/after-hours.sh check
cd ~/integracao-tv &&
git switch --detach c285a7391f8aa51127f7378af44771224b9cd328 &&
git diff --stat 5a7d22c HEAD &&
python -I -B scripts/deploy.py source &&
sudo python -I -B scripts/after_hours.py check
```

## 3. Arch Linux · Ativação por etapas

Começar pelo motor. A preparação requer acesso a pip para wsproto 1.3.2 e h11 0.16.0. O jogo não contacta Vercel. O instalador verifica o piloto original e, se presente, o manifesto e os ficheiros da distribuição After Hours anterior. Usa uma pasta separada, uma sobreposição 90-party-integration.conf e reinicia apenas o Remote Web. A instalação anterior e a sobreposição 80 permanecem disponíveis. Não há migração de esquema. Uma base de jogo existente passa por integrity_check e backup SQLite em ~/.local/state/adega-after-hours/backup-*.sqlite3. O instalador recusa um checkpoint ativo. Não apagar a base para desbloquear.

```bash
cd ~/integracao-remote &&
bash deployment/after-hours.sh install &&
bash deployment/after-hours.sh verify &&
bash deployment/after-hours.sh diagnose
```

Confirmar as três leituras HTTP 200, DNS e acesso no Safari antes da troca do menu. Se a verificação de arranque falhar, o instalador tenta reverter automaticamente. Verificar a unidade antes de uma nova tentativa.

No televisor, terminar a sessão dedicada pela opção Manutenção. Esperar até `pgrep -a -u adega-kiosk` não listar processos. Manter a ligação SSH. O menu aceita d507f62 ou o After Hours anterior 5a7d22c, sem aceitar conteúdo divergente nos ficheiros verificados.

```bash
cd ~/integracao-tv &&
sudo python -I -B scripts/after_hours.py install &&
sudo python -I -B scripts/after_hours.py verify
```

Voltar à sessão dedicada pelo LightDM. O backup fica em /opt/adega-kiosk-pilot/.integration-backup para a atualização da TV com After Hours, ou .after-hours-backup na primeira instalação. Não alterar LightDM, Plymouth, Firefox, certificados ou a base do Core.

## 4. Windows · Compilação e instalação de teste

Numa nova janela PowerShell, com o SDK no caminho habitual e JDK configurado, executar os comandos abaixo. Se o SDK estiver noutro local, ajustar apenas $Sdk. Ativar depuração USB no telefone de ensaio e confirmar o dispositivo autorizado.

```powershell
git clone --branch feature/adega-final-integration --single-branch https://github.com/imperador1k/Adega.git integracao-android
Set-Location integracao-android
git switch --detach 15a5a778510b596d9090b5e2736af565da204965
$Sdk = Join-Path $env:LOCALAPPDATA "Android\Sdk"
$Adb = Join-Path $Sdk "platform-tools\adb.exe"
$Tools = Join-Path $Sdk "build-tools\37.0.0"
& $Adb devices
& $Adb shell dumpsys package pt.adega.mobile | Select-String "versionCode=|versionName="
.\gradlew.bat --max-workers=2 testDebugUnitTest compileDebugAndroidTestKotlin lintRelease assembleDebug assembleRelease
```

O resultado release do Gradle não tem assinatura de distribuição. A base RC5 usa 7. A versão proposta é 1.0-rc6, código 8. Antes de assinar, confirmar que 8 é superior à instalação e nunca circulou associado a outro APK, inclusive fora do site. Se já circulou, parar e reservar um código superior. Abrir a pasta no Android Studio e usar Build → Generate Signed Bundle / APK → APK → release, com a chave existente apenas no computador do proprietário.

```powershell
$Apk = Read-Host "Caminho completo do APK assinado"
& "$Tools\apksigner.bat" verify --verbose --print-certs $Apk
& "$Tools\aapt.exe" dump badging $Apk | Select-String "^package:"
Get-FileHash -Algorithm SHA256 $Apk
```

Exigir verificação válida, certificado igual à referência anterior de confiança, identificador pt.adega.mobile e código correto. Só depois instalar localmente, sem desinstalar a versão anterior.

```powershell
& $Adb install -r $Apk
```

Não atualizar o manifesto público. Para verificar opcionalmente o portal num diretório separado com Node e npm, sem publicar, executar em PowerShell.

```powershell
git clone --branch feature/adega-final-integration --single-branch https://github.com/imperador1k/Adega-Website.git integracao-site
Set-Location integracao-site
git switch --detach f5913b497e4cc0dbafc92125d38f2b24831e5ca0
npm ci
npm run build
```

## 5. Primeira partida e aceitação física

1. No Android associado, iniciar sessão como proprietário e abrir After Hours → Anfitrião · Gerir sala. Em alternativa usar o painel do proprietário em `https://adega-connect.duckdns.org:9445/`. Deixar o painel aberto.
2. Na televisão abrir Jogar → After Hours. Escolher Quiz, uma ronda, todas as categorias e dificuldades, modo individual. Premir Criar sala. Conferir os dados e confirmar no telefone em 45 s. Em alternativa criar diretamente no painel do proprietário. Para outro jogo deixar a dificuldade em Todas, exceto no Quiz ou Música.
3. Verificar os seis algarismos e o QR da sala na TV. No iPhone, usar Câmara → Safari. Em Android usar a câmara ou Jogador → PIN ou QR. A página de jogo é `https://adega-connect.duckdns.org:9445/after/`. Entrar sem conta e sem credenciais do anfitrião. Escolher alcunha e mascote. Não aceitar alertas de certificado.
4. Conferir quem entrou. Na TV premir Começar e confirmar no telefone ou premir Começar diretamente no painel. O mesmo modelo aplica-se a avançar, validar, saltar e terminar. Mostrar o pódio antes de fechar para guardar os resultados.
5. Cronometrar da abertura do menu até à primeira pergunta com quatro pessoas. Objetivo inferior a um minuto. Repetir com 8 a 12 amigos. Não foi cronometrado em hardware real.

### Lista de aceitação

- [ ] Verificar IP privado, DNS e TLS em cada dispositivo. Testar com Internet desligada e rede local ativa depois de confirmar a resolução local.
- [ ] Confirmar autorização de rede local e câmara no Android, login preservado, descoberta, touchpad, teclado, exclusividade, heartbeat e histórico de confiança após atualizar.
- [ ] No Safari confirmar o teclado, votação, textos longos, segredo individual, bloqueio do ecrã, modo avião breve e recuperação na mesma aba.
- [ ] Confirmar visualmente QR, tamanho dos controlos, foco do comando, animações, HDMI e áudio no Acer. Confirmar também os jogos anteriores, Firefox restrito, regresso à TV e saída por Manutenção.
- [ ] Recusar uma proposta, deixar outra expirar e repetir depois de logout. Testar PIN errado, abstenção, ronda saltada, respostas simultâneas e pódio. Verificar que o jogador não adquire o comando.
- [ ] Testar uma partida prolongada com a TV e medir RAM, CPU e temperatura com free, top e sensores disponíveis. Ensaiar reinício numa sala de teste.
- [ ] Confirmar o regresso à versão anterior no Acer se houver falha. Não considerar a release aprovada por estes testes automatizados.

## 6. Reversão

Fechar a sala, sair da sessão gráfica e usar os mesmos clones. Só reverter as partes de facto instaladas. Se o arranque web falhou, confirmar primeiro se a sobreposição 90 ainda existe. A reversão protege alterações locais e não elimina o histórico do jogo.

```bash
cd ~/integracao-tv &&
sudo python -I -B scripts/after_hours.py rollback &&
sudo python -I -B scripts/after_hours.py check
cd ~/integracao-remote &&
bash deployment/after-hours.sh rollback &&
systemctl --user is-active adega-remote-web.service
systemctl --user show adega-remote-web -p WorkingDirectory -p DropInPaths
```

Voltar à sessão dedicada e repetir os testes do menu e do comando. Se a instalação anterior não tinha After Hours, o jogo deixará naturalmente de responder. A reversão normal conserva o SQLite compatível. Só recuperar um backup se necessário, depois de verificar que pertence a esta máquina. Este passo opcional substitui a base, conservando a cópia atual e os ficheiros auxiliares. Não executar durante uma sala ativa.

```bash
(
set -eu
cd "$HOME/.local/state/adega-after-hours"
ls -l backup-*.sqlite3
read -rp 'Nome do backup SQLite a restaurar: ' backup
[[ "$backup" =~ ^backup-[0-9]+\.sqlite3$ && -f "$backup" && ! -L "$backup" ]]
python -B - "$backup" <<'PY'
import sqlite3,sys
db=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)
if db.execute('pragma integrity_check').fetchall()!=[('ok',)]:
    raise SystemExit('Cópia inválida')
db.execute('SELECT id FROM checkpoint LIMIT 1')
PY
systemctl --user stop adega-remote-web
keep="antes-restauro-$(date +%s)"
mkdir -m 700 "$keep"
for f in party.sqlite3 party.sqlite3-wal party.sqlite3-shm party.sqlite3-journal; do
    if [[ -e "$f" ]]; then mv "$f" "$keep/"; fi
done
install -m 600 "$backup" party.sqlite3
systemctl --user start adega-remote-web
)
```

Em caso de erro manter o serviço parado até verificar a cópia anterior. No telefone não forçar downgrade nem apagar dados. Manter um dispositivo de ensaio até aceitar a atualização.

## 7. Evidência e limites

| Ensaio automatizado | Resultado |
|---|---|
| Python | 110 testes da aplicação e implantação, 220 do backend e 8 das verificações de instalação. Todos passaram |
| Android | 35 testes JVM passaram. Debug e release sem assinatura de distribuição compilados. APK inspecionado com aapt. Testes instrumentados compilados, sem execução no telefone. Lint release com 0 erros, 27 avisos e 2 sugestões |
| GTK em Xvfb | 46 testes por resolução a 1280×720, 1366×768 e 1920×1080. Uma inicialização do gestor de janelas a 720p falhou antes dos testes. A repetição passou |
| Portal | TypeScript e Vite compilaram. Sem publicação. A configuração desativa deploy Git desta branch |
| Atualização | Cópias das bases d507f62 e 5a7d22c passaram por check, install, verify, rollback e novo check. Web com HOME isolada, pacote anterior e backup SQLite real. Falha de SHA-256 deliberada detetada. Reversão passou. Conta, ip, systemctl e curl simulados neste ensaio do instalador |
| Exercício cruzado | Cliente de rede GTK, telefone Chromium móvel, Core, HTTP local, TLS, WSS, sala, aprovação, resposta, reload, revelação e pódio. A origem foi adaptada a localhost e o browser de teste aceitou o certificado temporário. A aprovação neste exercício utilizou a API autenticada. O ecrã GTK completo foi exercitado separadamente |

O simulador `python -B -m afterhours.simulate` usa loopback, uma base temporária do Core real, credenciais efémeras, certificado temporário validado explicitamente e sockets reais. Executar só numa máquina Linux de desenvolvimento isolada com a porta 8766 livre, Flask, wsproto, h11, websockets 16 e OpenSSL. Não correr no Acer operacional. A simulação cobre PIN inválido, recusa remota de proposta, autorização, repetição recusada, respostas concorrentes, quebra e regresso do WSS, pódio, reabertura do serviço web sobre SQLite, regresso à espera e logout. Não inicia X11 nem o adaptador real do Acer. Os tempos são do exercício automatizado com avanço imediato das fases, sem intervenção humana. O RSS inclui servidor e jogadores no mesmo processo.

| Jogadores | Tempo | Pico RSS acumulado |
|---:|---:|---:|
| 4 | 2,82 s | 45,3 MiB |
| 8 | 3,04 s | 53,8 MiB |
| 12 | 3,22 s | 63,2 MiB |
| 20 | 4,19 s | 77,6 MiB |

Ainda por validar no equipamento real estão o serviço systemd e a rede do Acer, o certificado público, o lançamento do APK assinado, o Safari e o tempo até à primeira pergunta. Os comandos PowerShell foram preparados em Linux. A atualização não autoriza produção, merge ou alteração de DNS.
