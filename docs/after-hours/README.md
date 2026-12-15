# ADEGA Originals · After Hours

**Candidato para ensaio local · 15 de dezembro de 2026**
Uma televisão, uma sala de cada vez, até 24 jogadores. Começa com quatro pessoas e uma ronda de Quiz. A instalação de sexta-feira, 18 de dezembro, depende do ensaio no Acer e nos telemóveis reais.

[Instalação e reversão](#instalar-no-acer) · [Android e Safari](#telemóveis) · [Contrato de rede](#contrato-de-rede) · [Validação](#validação) · [Televisão e capturas](https://github.com/imperador1k/ADEGA-OS/blob/5a7d22c76102d9e2a94cd6de9e3c4e0b7e1cbe3c/docs/AFTER-HOURS.md)

## Revisões

As três branches chamam-se `feature/adega-after-hours`. Nenhuma requer integrar a main para ensaiar.

| Repositório | Ponto de partida confirmado | Alterações |
|---|---|---|
| Adega | `feature/adega-connect` fe804cc → Remote Web ba17a08 → `feature/adega-web-autostart` 34a732f | 61a69ab motor, conteúdos, APK em código-fonte, clientes, instalação e capturas. ed43536 integração com a sessão do Core |
| ADEGA-OS | `feature/adega-ios-connect` d507f62 | 6079331 televisão e instalação. 5a7d22c pré-requisitos e teste incremental |
| Adega-Website | `feature/adega-ios-web-access` 1c16826 | b0ff280 guia de jogos e instruções. Deploy Git da branch desativado na configuração Vercel |

O website pode ficar desligado. A secção pública é informativa e não contém uma ligação ativa à sala. O jogo não usa serviços externos de jogo. O nome DNS, a cadeia de confiança pública e a renovação do certificado do Remote Web continuam a ser necessários. Não publicar o IP do hotspot, abrir portas ou instalar uma CA privada nos iPhones.

## Uma primeira partida

1. Na TV, escolher **Jogar → After Hours**. O menu fica aberto num ecrã GTK de leitura. Som e movimento são independentes. Esc ou Voltar devolve o foco ao menu.
2. Num telemóvel do proprietário, abrir `https://adega-connect.duckdns.org:9445/`. Iniciar sessão como proprietário e expandir **ADEGA Originals / After Hours**. Não é preciso adquirir o comando do Acer. Escolher Quiz, grupo, uma ronda e filtros «Todas». Premir **Abrir sala**.
3. Os jogadores usam o QR da TV ou o PIN de seis algarismos em `/after/`. Escolhem uma alcunha e uma de 12 mascotes. A opção de guardar a alcunha na época começa desligada. O proprietário pode participar noutra aba, mantendo a aba da gestão aberta.
4. Confirmar os nomes na TV antes de carregar em **Começar**. Não há entradas novas durante as rondas. Se entrar alguém inesperado, fechar a sala e criar outra. Evitar fotografar o PIN ativo.
5. Cada participante responde ou passa. O anfitrião pode terminar uma fase, saltar o desafio, validar uma prestação ou avançar depois da revelação. Selecionar **Mostrar pódio** para registar a partida. **Fechar sala** encerra as sessões. Sair da janela da TV não fecha a sala.

### Capturas dos clientes

Chromium em formato de telemóvel, com HTTPS local e identidade do proprietário de teste. A verificação do certificado de ensaio foi dispensada apenas no navegador automatizado. O simulador WSS usou confiança explícita no certificado temporário. Estas imagens não demonstram uma sessão no Safari ou no Android físico.

| Entrada | Sala | Pergunta |
|---|---|---|
| ![Entrada](screens/join.png) | ![Sala](screens/player.png) | ![Pergunta](screens/question.png) |

[Revelação](screens/result.png) · [Gestão do anfitrião](screens/host.png) · [TV em GTK, 1080p](https://github.com/imperador1k/ADEGA-OS/blob/feature/adega-after-hours/docs/AFTER-HOURS.md)

## Jogos e catálogo

| Jogo | Fichas | Meta | Fluxo por ronda, em segundos |
|---|---:|---:|---|
| Quiz da Adega | 42 | 1 000 | answer 25. Escolha, V/F, estimativa ou ordenação, com explicação |
| Roleta da Adega | 17 | 300 | spin 4 → perform 45. Sorteio e desafio, incluindo equipas |
| Eu Nunca | 14 | 350 | vote 25. Total agregado só a partir de três votos efetivos |
| Quem é Mais Provável? | 14 | 350 | vote 25. Revelação conjunta |
| O Impostor | 30 | 300 | clues 60 → discuss 40 → vote 25. Um a quatro impostores, sempre em minoria |
| Desafio Musical | 9 | extra | answer 25. Seis perguntas e três sequências originais sintetizadas na TV |
| 5 Segundos | 15 | 200 | perform 5 → judge 20. Validação pelo anfitrião |
| Respostas Anónimas | 12 | 150 | write 60 → vote 35. Respostas baralhadas e sem assinatura |
| Palavra Proibida | 20 | 200 | perform 45 → judge 20. Pistas privadas e equipas |
| Não Te Rias | 10 | 50 | perform 30 → vote 20. O intérprete não vota |
| O Tribunal da Adega | 10 | 100 | defence 60 → vote 25. Defesa, acusado e juiz são sorteados. Os outros votam |
| A Grande Final | 0 adicionais | — | Alterna jogos elegíveis e acumula pontuação |

**184 das 3 000 fichas pedidas, mais 9 musicais.** As 193 passaram pelo validador automático de estrutura, identificadores, opções e repetições textuais normalizadas. Faltam 2 816 no catálogo principal. Não houve auditoria factual independente de todas as perguntas nem deteção semântica de paráfrases. Fazer revisão editorial antes de alargar. Não há música comercial, importação de gravações, penalizações por não beber ou decréscimo de pontos. Pode passar-se sem justificação. Um brinde ou uma alternativa pode ser combinado à mesa.

A intensidade é um teto, de Descontraído a Engraçado e Atrevido. Reservar o último para adultos que concordem. Usar dificuldade «Todas» fora de Quiz e Música. Para experimentar todos os jogos, reunir pelo menos quatro pessoas e escolher um impostor. Com filtros estreitos, o conjunto elegível pode esgotar-se. A seleção dá prioridade ao conteúdo menos recentemente visto pelo mesmo grupo. A Grande Final evita repetir imediatamente o tipo de jogo se existir alternativa.

O Quiz e a Música dão 100 pontos pelo acerto ou pela estimativa mais próxima, mais até 50 pelo tempo se ativado. No Impostor vence o grupo se o mais votado, sem empate, for impostor. Cada vencedor recebe 100 quando há votos. Os desafios validados dão 100 e cada voto anónimo recebido vale 50. Não Te Rias dá 100 se os risos superarem as resistências. Os restantes modos são sociais, sem pontos. A classificação por equipas soma Ouro e Cobre. A TV apresenta os três primeiros e até nove barras. Os telemóveis têm a classificação completa. Uma partida só de modos sociais pode acabar empatada.

### Arquitetura

```mermaid
flowchart LR
  A[Android · Compose e WebView] -->|HTTPS e WSS| W[Remote Web local · 9445]
  I[iPhone · Safari] -->|HTTPS e WSS| W
  H[Anfitrião · Remote Web] -->|HTTPS| W
  TV[TV GTK · Jogar] -->|HTTPS local só leitura| W
  W -->|auth/me da sessão de proprietário| C[Core existente]
  W --> E[Party Engine · um processo]
  E --> P[Pacotes JSON privados]
  E --> D[(SQLite próprio)]
```

O transporte opcional é montado apenas com `ADEGA_AFTER_HOURS=1`. O motor em `afterhours/engine.py` decide as fases, prazos, opções, submissões e pontos sob um único bloqueio. Executar só uma instância com vários threads. O servidor de desenvolvimento Flask/Werkzeug do piloto continua a ser uma limitação para uso permanente. O adaptador WSS usa o socket do Werkzeug. Não o colocar atrás de um proxy nem o expor à Internet. O GTK consulta o estado em segundo plano a cada 850 ms sem sobrepor leituras. O painel do proprietário atualiza quando aberto e visível. O site público não participa nesta cadeia.

## Contrato de rede

Origem única `https://adega-connect.duckdns.org:9445`. Sem query string. Host exato, HTTPS obrigatório, Origin exata em POST e WSS, JSON de até 8 192 bytes em POST e respostas sem cache. Caminhos abaixo relativos a `/api/party/`.

| Método | Caminho | Credencial e corpo | Resultado |
|---|---|---|---|
| GET | catalog | Público na rede | games, avatars, levels, categories sem respostas |
| GET | screen | IP de origem igual ao IP privado onde o serviço escuta | Estado da TV, PIN apenas em lobby. Não é uma credencial de proprietário |
| POST | host | Authorization Bearer do proprietário, command e campos abaixo | Estado da TV, histórico ou confirmação de gravação |
| POST | join | pin (texto), name (até 18 caracteres), avatar (índice), profile (booleano opcional) | token e state |
| POST | state | Authorization Party e objeto vazio | Estado privado |
| POST | answer | Authorization Party, room, step, value | Novo estado privado |
| WSS | live | Ticket de jogador no primeiro frame de texto | Estados privados completos |

O cabeçalho é `Authorization: Party <ticket>` ou `Authorization: Bearer <sessão>`. Identidade e perfil OWNER revalidados via `/api/v2/auth/me` para cada operação de gestão. A sala pertence à conta que a iniciou. Nenhum ticket de jogo é aceite no proxy do Core. Erros de validação devolvem 400, falta de autorização 403, excesso de corpo 413 e excesso de frequência 429 em POST. Por endereço e por minuto, 12 tentativas de entrada, 90 pedidos do anfitrião, 180 de jogo e 30 aberturas WSS. Até 32 sockets em simultâneo. Os limites são partilhados por clientes que usem o mesmo IP.

Exemplo de criação, no corpo de um POST autenticado a host.

```json
{"command":"create","game":"quiz","rounds":5,"group":"Amigos","level":0,"category":"Todas","difficulty":"Todas","speed":false,"teams":false,"spies":1}
```

- `game` aceita quiz, wheel, never, likely, spy, music, five, anonymous, forbidden, laugh, court e final. A API admite 1 a 30 rondas e intensidade 0 a 2.
- `state` lê a sala. `next` inicia ou avança. `skip` salta uma ronda em curso. `accept` aceita o desempenho na fase judge. `close` encerra. Enviar os últimos `room` e `step` com estas quatro mutações. Se a fase já mudou, reler o estado sem repetir uma ação às cegas.
- `history` recebe group e devolve history, hall e teams. `question` só funciona com a sala fechada. Recebe prompt, choices com a primeira opção correta e note. A apresentação baralha as opções.
- Fluxo global `idle → lobby → fases do jogo → result → ronda seguinte ou podium → idle`. O prazo é avaliado no servidor ao processar leituras e comandos. Só o anfitrião passa da espera ou da revelação à fase seguinte. A expiração é de quatro horas desde a criação, verificada no próximo acesso.
- `value` aceita um índice a partir de zero, uma permutação de índices, um inteiro na estimativa, texto até 90 caracteres na escrita ou `Passo`. Há uma submissão por jogador e fase. O servidor rejeita as opções excluídas, incluindo o voto na própria resposta anónima.

### Eventos e recuperação

Em `wss://adega-connect.duckdns.org:9445/api/party/live` o primeiro frame deve conter só o ticket de 43 caracteres em até quatro segundos. Nunca o incluir no URL. Depois o canal é de leitura. Ping após 20 s e espera de 12 s pelo pong. As mutações usam POST. Ao entrar ou mudar a fase, a composição da sala ou a confirmação pessoal de resposta, o servidor envia um objeto JSON completo. Campos comuns incluem room, step, phase, now e end em segundos Unix, duration, game, round, rounds, players e teams. Campos opcionais incluem me, canAnswer, submitted, excluded, actor, roles, secret, options, prompt, result e ranking. A TV não recebe secret. O resultado correto só aparece na revelação. No exercício de ouvido a TV precisa das notas para reproduzir o som.

O QR contém `https://adega-connect.duckdns.org:9445/after/#` seguido de seis algarismos. O fragmento preenche o PIN localmente. O ticket aleatório de 32 bytes permanece em sessionStorage no separador e apenas o seu resumo fica no ponto de recuperação. Uma interrupção faz reler o estado e abrir novo WSS, sem reenviar respostas. Manter a aba ou a WebView aberta. Sair apaga a sessão local, mas o lugar fica ocupado até ao fecho. Destruir o processo ou fechar o separador pode impedir o regresso nessa partida. Num reinício do servidor a sala regressa à espera com participantes, pontuação e número de rondas já iniciadas. A ronda interrompida é consumida. Sem recuperação de respostas pessoais.

## Instalar no Acer

Usar uma janela de manutenção, com a conta pessoal e uma sessão SSH independente. Confirmar previamente a impressão digital SSH habitual. Substituir apenas o endereço pedido no terminal. Em caso de divergência, parar e comparar a instalação com as bases indicadas. Não forçar hashes, não executar como adega-kiosk nem fazer pull sobre a árvore em uso.

```bash
read -rp 'IP privado atual do Acer: ' ACER
ssh "imperador1k@$ACER"
```

Na conta de manutenção, verificar o piloto existente. O ensaio pressupõe a instalação [Remote Web autónoma](../releases/REMOTE-WEB-AUTOSTART.md) e a [base iOS do menu](https://github.com/imperador1k/ADEGA-OS/blob/d507f6295a6919b11d6801b9025449f4d35924ac/docs/IOS-CONNECT.md). Se faltarem, não executar a atualização incremental. Verificar a data, o certificado público, o endereço e a disponibilidade das ferramentas.

```bash
id -un
date -Is
systemctl --user is-active adega-remote-web adega-kiosk-core adega-kiosk-tls adega-discovery
command -v git python ip curl qrencode paplay
openssl x509 -in ~/.adega-web-tls/fullchain.pem -noout -dates -checkhost adega-connect.duckdns.org
getent ahostsv4 adega-connect.duckdns.org
ip -4 route get 1.1.1.1
df -h "$HOME" /opt
```

A consulta de rota lê a tabela local. Confirmar que os clientes resolvem o nome para o IPv4 privado do Acer na rede definitiva. A opção `--resolve` da verificação local não comprova o DNS nos telemóveis. Não prosseguir para o convívio enquanto a origem HTTPS não abrir sem avisos. Nunca usar `-k`. O som requer paplay. A instalação precisa de acesso Git e pip. A partida decorre na rede local.

### Preparar sem alterar o sistema

Usar pastas novas. Os comandos fixam as revisões ensaiadas. O documento é posterior ao commit de código, pelo que deve ser consultado no GitHub.

```bash
git clone --branch feature/adega-after-hours --single-branch https://github.com/imperador1k/Adega.git ~/after-remote
git clone --branch feature/adega-after-hours --single-branch https://github.com/imperador1k/ADEGA-OS.git ~/after-tv
cd ~/after-remote &&
git switch --detach ed43536521a3db2f8480ee1be04242d016720500 &&
git diff --stat 34a732f HEAD &&
bash deployment/after-hours.sh check
cd ~/after-tv &&
git switch --detach 5a7d22c76102d9e2a94cd6de9e3c4e0b7e1cbe3c &&
git diff --stat d507f62 HEAD &&
python -I -B scripts/deploy.py source &&
sudo python -I -B scripts/after_hours.py check
```

Confirmar os dois checks antes de continuar. Rever os scripts antes de os executar com privilégios. Verificar com `systemctl --user cat adega-remote-web.service` se existem sobreposições locais incompatíveis.

### Ativar o motor e verificar

```bash
cd ~/after-remote &&
bash deployment/after-hours.sh install &&
bash deployment/after-hours.sh verify
```

Esta operação reinicia apenas o Remote Web e interrompe as sessões web correntes. Cria `~/.local/share/adega-after-hours` por git archive, valida os módulos com wsproto 1.3.2 e h11 0.16.0 privados e gera SHA256SUMS. Guarda unit.before, exporta a base de jogo pré-existente e instala a sobreposição `~/.config/systemd/user/adega-remote-web.service.d/80-after-hours.conf`. A unidade base e a instalação original ficam intactas. O instalador tenta reverter se a verificação de arranque falhar. Se falhar, verificar o estado antes de repetir. A árvore de preparação falhada pode permanecer com o sufixo .failed e a data.

### Ativar o menu

Terminar a sessão gráfica dedicada pela opção Manutenção. Esperar que `pgrep -a -u adega-kiosk` não devolva processos. Manter a conta pessoal por SSH. O instalador recusa uma sessão ativa.

```bash
cd ~/after-tv &&
sudo python -I -B scripts/after_hours.py install &&
sudo python -I -B scripts/after_hours.py verify
```

O destino é `/opt/adega-kiosk-pilot`. A cópia .after-hours-backup preserva screen.py e theme.css. É acrescentado afterhours.py. Voltar à sessão dedicada pelo LightDM, sem editar a configuração. Confirmar Jogar, os jogos originais e o regresso à janela principal. Repetir a verificação web com a sessão em funcionamento.

### Reversão

Fechar a sala, guardar os dados que interessam e voltar a sair da sessão gráfica pela Manutenção. Reverter apenas as partes efetivamente instaladas e usar os mesmos clones. Se o instalador já reverteu automaticamente, confirmar o estado em vez de repetir a reversão.

```bash
cd ~/after-tv &&
sudo python -I -B scripts/after_hours.py rollback &&
sudo python -I -B scripts/after_hours.py check
cd ~/after-remote &&
bash deployment/after-hours.sh rollback &&
systemctl --user is-active adega-remote-web.service
```

Voltar à sessão dedicada. Verificar o Remote Web original, o comando e o menu anterior. A reversão web retira a sobreposição e arquiva a pasta com sufixo .disabled. Não elimina o SQLite do jogo. Perante alterações locais, preservar os ficheiros e investigar a divergência antes de substituir seja o que for.

## Telemóveis

### Android Studio e teste em Android

Abrir a raiz de Adega em Android Studio com Android SDK 37 e a versão Java usada na validação do projeto (25). O applicationId continua a ser `pt.adega.mobile`. A revisão propõe `versionCode 6` e `1.0-rc4` como sequência da base 5. Confirmar que 6 nunca foi distribuído para outro binário antes de assinar. Se já tiver sido usado, reservar um superior e atualizar a nota correspondente em docs/releases/notes. O build de release local de validação é **sem assinatura**.

```bash
git clone --branch feature/adega-after-hours --single-branch https://github.com/imperador1k/Adega.git after-android
cd after-android
git switch --detach ed43536521a3db2f8480ee1be04242d016720500
bash gradlew --max-workers=2 testDebugUnitTest compileDebugAndroidTestKotlin lintRelease assembleDebug assembleRelease
adb devices
adb shell dumpsys package pt.adega.mobile | grep -E 'versionCode=|versionName='
```

Usar **Build → Generate Signed Bundle / APK → APK → release** no computador do proprietário, com a chave existente guardada localmente. Definir o caminho para o ficheiro efetivamente gerado e usar as Build Tools do SDK. Comparar a impressão digital com uma versão anterior de confiança. Se divergir ou se o versionCode não subir, parar.

```bash
read -rp 'Caminho do APK release assinado: ' APK
apksigner verify --verbose --print-certs "$APK"
aapt dump badging "$APK" | head -1
sha256sum "$APK"
```

Só depois dessa comparação e num dispositivo de ensaio autorizado, atualizar mantendo os dados.

```bash
adb install -r "$APK"
```

Abrir After Hours nas boas-vindas ou no ecrã principal. Testar introdução do PIN e depois QR, permissões da câmara, vibração se suportada, perda breve de Wi-Fi e voltar atrás. Confirmar em separado descoberta, dispositivos de confiança, touchpad, teclado, controlo exclusivo, atualização e acesso às aplicações. Não desinstalar a app existente para contornar incompatibilidades de assinatura. Não publicar o binário de teste.

A entrada e a leitura QR são nativas. O jogo partilha o cliente web numa WebView limitada à origem e aos caminhos necessários, sem bridge JavaScript, token do Core ou exceção TLS. A vibração usa a API do navegador quando disponível. A gestão da sala está no Remote Web do proprietário.

### Safari

1. Ligar o iPhone ao Wi-Fi da TV sem isolamento entre clientes. Testar `https://adega-connect.duckdns.org:9445/after/` no Safari atualizado. Parar se aparecer um alerta TLS ou uma página externa.
2. Ler o QR com a Câmara. Verificar os seis algarismos preenchidos e entrar sem conta. Repetir com entrada manual noutro dispositivo. Manter a aba aberta.
3. Responder, interromper brevemente o Wi-Fi e voltar. Confirmar que a resposta continua aceite uma única vez. Bloquear e desbloquear o ecrã, testar a visibilidade dos segredos e o teclado no modo anónimo.
4. Fechar a sala pelo proprietário e confirmar que o acesso expira. Verificar QR à distância do sofá. Em caso de falha comparar a resolução DNS no telefone e no Acer, o relógio, o certificado e a rede local. Não contornar o TLS.

## Dados e novos pacotes

SQLite em `~/.local/state/adega-after-hours/party.sqlite3`. Os pontos de recuperação temporários incluem alcunhas para reconstituir a sala. No histórico, perfis sem adesão explícita ficam sem nome. Não são guardadas respostas de confissões, textos anónimos de jogadores nem as palavras distribuídas por jogador. O texto mostrado pode ser reconhecível e os pontos podem dar pistas sobre a autoria. Evitar informações íntimas ou identificáveis. Os pacotes e as perguntas da casa são partilhados entre grupos. O histórico e a seleção antirrepetição usam o nome do grupo. Reutilizar exatamente o mesmo nome. Os perfis por alcunha não comprovam a identidade.

As épocas usam o ano local do Acer, os últimos 100 registos consultados por grupo, totais individuais e por equipas e vitórias. O painel mostra um resumo e três títulos possíveis. Não há sistema completo de medalhas nem gestão avançada de perfis. Fechar a sala antes de exportar. O backup inclui conteúdos personalizados, histórico e fichas já vistas. Não transfere uma sessão ativa.

Exemplo de pacote adicional a guardar em `~/novo-pacote.json`. Não conta para o total.

```json
{"schema":1,"cards":[{"id":"casa-sala-001","game":"five","category":"Na sala","level":0,"prompt":"Diz três coisas que iam fazer falta se o sofá desaparecesse."}]}
```

Usar [o catálogo](../../afterhours/packs/noite.json) como modelo e [o validador](../../afterhours/catalog.py) como referência. Identificadores estáveis em minúsculas, algarismos, hífen ou sublinhado. Quiz e Música exigem difficulty, kind, choices, answer e note. Índices começam em zero. As estimativas têm lista vazia e resposta inteira. A ordenação exige uma permutação. Spy requer word e forbidden requer ainda banned. Verificar as fontes factuais, consentimento e direitos antes de importar. Os ficheiros de importação têm limite de 8 MB.

```bash
cd ~/after-remote
PY="$HOME/adega-pilot-v06/.venv/bin/python"
"$PY" -B -m afterhours.manage validate
systemctl --user stop adega-remote-web.service
umask 077
BACKUP="$HOME/after-$(date +%Y%m%d-%H%M%S).json"
"$PY" -B -m afterhours.manage export "$BACKUP"
```

Confirmar o sucesso da exportação e executar **uma** das operações seguintes apenas se necessária, na mesma shell. A importação valida o conjunto antes de gravar. O restauro substitui o histórico e faz outra cópia prévia. A eliminação é destrutiva e não apaga as cópias externas. Guardá-las em local privado.

```bash
# Acrescentar um pacote
"$PY" -B -m afterhours.manage add "$HOME/novo-pacote.json"
```

Em alternativa, restaurar a exportação anterior.

```bash
"$PY" -B -m afterhours.manage restore "$BACKUP" --confirm
```

Apenas para apagar todos os dados locais do jogo.

```bash
"$PY" -B -m afterhours.manage erase --confirm
```

No fim, inclusive se a importação for recusada, voltar a iniciar o serviço e verificar.

```bash
systemctl --user start adega-remote-web.service
sleep 5
bash deployment/after-hours.sh verify
```

## Validação

| Ensaio | Resultado observado |
|---|---|
| Adega | 109 testes em tests, incluindo 14 de After Hours, mais 8 de instalação e 220 de backend. 337 passaram |
| Perfis e isolamento | Core real em processo com identidade temporária. Login, criação, rejeição de ticket de jogador no controlo, logout e recusa de avanço com sessão revogada |
| Motor | Fluxos dos 12 modos, privacidade, votação, duplicação, fases, limites, recuperação, equipas, pontuação, histórico e pacotes |
| Android | 32 testes JVM aprovados. Debug e release sem assinatura de distribuição compilados. Testes instrumentados apenas compilados. Lint release com 0 erros, 24 avisos e 2 sugestões |
| GTK | 45 testes por resolução em 1280×720, 1366×768 e 1920×1080 em Xvfb. Mais um teste incremental isolado. Capturas com estados fornecidos pelo motor em ensaio |
| Web | Chromium móvel, entrada, resposta, resultado, pódio e painel do proprietário com Core de teste. Website com TypeScript e Vite compilado. Aviso de diretiva de módulo em lucide-react |
| Instalação | Menu em cópia de d507f62 com verificação e reversão. Web em HOME temporário, pip real e substitutos de id, ip, systemctl e curl. SHA-256 detetou uma alteração deliberada e a reversão permitiu novo check |

Última simulação de uma ronda de Quiz por tamanho. Clientes concorrentes via HTTPS/WSS em loopback, identidade do proprietário simulada, TLS local validado, submissões, reconexão do primeiro jogador com resposta preservada, resultado e pódio. Fases avançadas manualmente pelo programa de teste. O tempo cobre a sequência de jogo automatizada e o RSS é o pico cumulativo do processo Linux com servidor e clientes. Estes números não medem a latência do Wi-Fi nem os recursos do Acer.

| Jogadores | Tempo | Pico RSS | Resultado |
|---:|---:|---:|---|
| 4 | 1,04 s | 34,8 MiB | passou |
| 8 | 1,16 s | 38,4 MiB | passou |
| 12 | 1,15 s | 43,1 MiB | passou |
| 20 | 1,28 s | 47,2 MiB | passou |

Repetir no computador de desenvolvimento Linux, em ambiente virtual com as dependências do Core, OpenSSL e portas de loopback livres. Não instalar estas ferramentas no serviço do Acer.

```bash
python3 -m pip install Flask==3.1.3 wsproto==1.3.2 h11==0.16.0 websockets==16.0
python3 -B -m unittest discover -s tests
python3 -B -m unittest discover -s tools/deployment-checks
python3 -B -m unittest discover -s backend/tests
python3 -B -m afterhours.simulate
```

No clone ADEGA-OS com GTK, Xvfb, D-Bus, xfwm4 e wmctrl, usar `SIZE=1366x768 sh scripts/test-x11.sh` e repetir para as outras duas resoluções. No clone do website usar `npm ci && npm run build`. Não é necessário efetuar deploy.

## Sexta-feira · 18 de dezembro de 2026

- [ ] Guardar as revisões e cópias. Confirmar que a sessão de manutenção por SSH funciona mesmo com a TV fechada.
- [ ] Confirmar IP privado, DNS nos telemóveis, hora, validade e renovação TLS, Wi-Fi sem isolamento e ausência de exposição WAN.
- [ ] Verificar os dois instaladores. Confirmar a aplicação Android release assinada e o Safari físico, começando com quatro pessoas.
- [ ] Ler o QR do sofá. Confirmar volume e HDMI, legibilidade de nomes longos, pódio, modo silencioso, redução de movimento e os exercícios musicais com o som ligado.
- [ ] Jogar cada modo incluindo segredos do Impostor, abstenção, empate, validação do anfitrião, desafio saltado e uma Grande Final.
- [ ] Confirmar recuperação de Wi-Fi, expiração da sala, logout do proprietário, revogação, recuperação do serviço, separação dos grupos e restauro de uma exportação de ensaio.
- [ ] Medir no Acer com TV ativa durante pelo menos uma partida completa. Observar `free -h`, `top` e `systemctl --user status adega-remote-web.service`. Verificar temperatura, áudio, fluidez e retorno ao menu. Repetir com tantos aparelhos reais quanto possível.
- [ ] Revalidar Firefox restrito, jogos existentes, biblioteca, Core, TLS, descoberta e controlo exclusivo. Se houver regressão, reverter e manter o menu anterior.
- [ ] Só depois da validação física decidir sobre integração, publicação Android e Vercel. Nenhuma destas ações está automatizada nesta entrega.
