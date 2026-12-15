# ADEGA Connect · Ensaio no Acer

[Galeria GTK e arquitetura da autorização](https://github.com/imperador1k/ADEGA-OS/blob/feature/adega-connect-settings/docs/CONNECT.md)

**Sem distribuição autorizada.** Candidato Android pt.adega.mobile, 1.0-rc3 (5). A RC2 instalada pode testar a correção de descoberta sem substituir a aplicação. O novo leitor QR requer o código 5.

## Diagnóstico confirmado

No Acer, NetworkManager, wpa_supplicant e Avahi estão ativos. Os três serviços de utilizador também. A pesquisa local não devolveu anúncios. A ponte estava disponível e a CA presente, mas a sonda HTTPS falhou com Missing Authority Key Identifier. Em Python recente a validação estrita do OpenSSL exige a extensão AKI. O comando openssl verify normal e a autenticação Android podem ter sucesso simultaneamente. Sem a sonda, o processo de descoberta fica ativo mas não lança avahi-publish-service.

A correção começa sempre com a validação estrita. Exclusivamente perante o erro 85, repete a ligação com o perfil de validação anterior e exige a igualdade integral do certificado DER apresentado com o server.pem local, além da CA, nome SAN adega.home.arpa, finalidade e validade. Rejeita outra identidade antes do GET. O Core e o cliente Android não relaxam o TLS. A geração futura explicita AKI e SKI. **Não regenerar a CA, não substituir certificados nem executar init no Acer.** O problema de publicação está identificado. A passagem de multicast pelo ponto de acesso até ao Android ainda exige ensaio.

## 1. SSH e código verificado

Usar o IP atual confirmado no Acer. O comando abaixo usa o endereço observado no diagnóstico. Se tiver mudado, substituir apenas o endereço. Confirmar a chave do servidor SSH por uma referência conhecida. Não enviar credenciais pelo chat.

```bash
ssh -t imperador1k@10.70.29.213
```

Na sessão SSH, com acesso GitHub já configurado para os repositórios, usar uma pasta nova. Executar cada bloco só após o anterior terminar com sucesso. Parar perante qualquer divergência. Não executar como adega-kiosk.

```bash
mkdir -m 700 ~/adega-connect-5 &&
cd ~/adega-connect-5 &&
git clone --single-branch -b feature/adega-connect https://github.com/imperador1k/Adega.git remote &&
git clone --single-branch -b feature/adega-connect-settings https://github.com/imperador1k/ADEGA-OS.git tv &&
git -C remote switch --detach c6b7bd6561354e407d2c9498b2df26d9c689a7dd &&
git -C tv switch --detach 8ac24b34fe1a4c75246d747c93f176344b075103 &&
test -z "$(git -C remote status --porcelain)" &&
test -z "$(git -C tv status --porcelain)" &&
python -I -B tv/scripts/deploy.py source &&
bash remote/deployment/update-connect.sh check &&
sudo python -I -B tv/scripts/connect.py check
```

Se o Acer não tiver acesso ao GitHub, clonar os dois repositórios nas mesmas branches num computador autorizado e copiar as duas pastas incluindo .git com `scp -r remote tv imperador1k@10.70.29.213:adega-connect-5/` após criar a pasta remota. Não copiar ficheiros de trabalho com segredos. Retomar nos comandos git switch.

## 2. Corrigir primeiro a descoberta

Manter a sessão cinematográfica aberta. O ficheiro de estado em /run permite ao menu ler apenas o IP, a fase da sonda e o estado do publicador. A origem pertence ao utilizador de manutenção e a informação não é usada para conceder acesso. Não substituir uma configuração preexistente.

```bash
cd ~/adega-connect-5 &&
sudo test ! -e /etc/tmpfiles.d/adega-connect.conf &&
sudo test ! -e /run/adega-connect &&
printf '%s\n' 'd /run/adega-connect 0755 imperador1k - -' | sudo tee /etc/tmpfiles.d/adega-connect.conf >/dev/null &&
sudo systemd-tmpfiles --create /etc/tmpfiles.d/adega-connect.conf &&
bash remote/deployment/update-connect.sh install &&
bash remote/deployment/update-connect.sh verify
```

O script verifica os SHA-256, faz uma cópia antes da troca, substitui apenas discovery.py e reinicia adega-discovery.service. Se a verificação falhar, consultar o diagnóstico e repetir apenas verify com o menu aberto.

```bash
journalctl --user -u adega-discovery -n 15 --no-pager
cat /run/adega-connect/status.json
avahi-browse -prt _adega._tcp
systemctl --user is-active adega-kiosk-core adega-kiosk-tls adega-discovery
```

Esperar ready ou ready-pinned e uma entrada IPv4 ADEGA com protocolo 1, porta 9443 e IP atual. Na RC2 usar **Voltar a procurar a ADEGA**. Um IP guardado também pode funcionar, por isso confirmar a origem com os registos do código 5 ou num dispositivo sem IP anterior. Se o anúncio existir apenas no Acer, comparar a partir de outro cliente da mesma rede e verificar multicast e isolamento do ponto de acesso.

## 3. Menu cinematográfico

Confirmar dependências. O Acer já confirmou nmcli e qrencode. O som necessita de pactl na sessão e a leitura do ecrã usa xrandr.

```bash
command -v nmcli qrencode pactl xrandr ip
systemctl is-active NetworkManager avahi-daemon
```

Na televisão fechar aplicações e terminar a sessão ADEGA pela opção Manutenção. Evitar novo início de sessão durante a troca. O instalador recusa processos ativos da conta dedicada. Usar SSH como proprietário.

```bash
cd ~/adega-connect-5 &&
sudo python -I -B tv/scripts/connect.py install &&
sudo python -I -B tv/scripts/connect.py verify
```

Apenas screen.py, theme.css e quatro novos ficheiros são instalados. Não toca nos jogos, launcher, ponte existente, Firefox, dados de utilizadores, unidades autónomas ou chaves. A cópia fica em /opt/adega-kiosk-pilot/.connect-backup. Voltar a iniciar a sessão gráfica adega-kiosk da forma habitual e repetir `bash ~/adega-connect-5/remote/deployment/update-connect.sh verify`. Na televisão abrir a roda dentada. Conferir os seis separadores e confirmar que o QR acompanha uma mudança de IP.

## 4. Aprovação de operações

O convidado pode consultar dados e pesquisar redes. Quando escolher ligar a uma rede, alterar o som ou solicitar energia, o anfitrião tem dois minutos para executar no SSH interativo da conta imperador1k:

```bash
sudo -k /usr/bin/python -I -B /opt/adega-kiosk-pilot/adega_ui/approval.py
```

Conferir a operação e o valor, incluindo o BSSID Wi-Fi ou o índice da saída. Escrever CONFIRMO apenas para essa operação. Uma resposta diferente recusa. A palavra-passe de Wi-Fi, se necessária, é introduzida no pedido interativo de nmcli. Para testar uma transição de Wi-Fi preferir SSH sobre Ethernet ou ter acesso físico, pois a ligação pode cair. Não há sudo para o menu, terminal na TV ou serviço privilegiado permanente. O mecanismo depende das permissões sudo já existentes do proprietário. Uma rede empresarial ou uma política que bloqueie a pesquisa pode requerer manutenção fora do menu.

## 5. Android

Abrir a branch feature/adega-connect no Android Studio com SDK 37. Sincronizar Gradle e usar Generate Signed Bundle / APK → APK → release com a chave habitual local. Confirmar a impressão digital contra o código 4 assinado, pt.adega.mobile, 1.0-rc3 e código 5. Com APK definido para o caminho real e um único dispositivo autorizado:

```bash
apksigner verify --verbose --print-certs "$APK"
aapt2 dump badging "$APK" | head -1
sha256sum "$APK"
adb install -r "$APK"
adb shell setprop log.tag.AdegaConnect DEBUG
adb logcat -s AdegaConnect:D
```

Usar Ctrl+C para terminar o log. Desativar com `adb shell setprop log.tag.AdegaConnect INFO`. O diagnóstico inclui nsd.started, nsd.found, resolve.ok, presença e validade de TXT, https.verified e saved.begin no recurso à alternativa. Não inclui o QR, credenciais, endereços, conteúdo TXT ou erros brutos. A consulta de endereços não autentica ninguém.

O QR contém apenas `ADEGA:1:<IPv4 privado>`. A versão fixa o nome TLS e a porta. Não aceita URLs, parâmetros, espaço, loopback ou endereços públicos. A leitura é local pelo ZXing. A permissão de câmara só é pedida ao escolher a opção. O endereço da leitura só é guardado após a validação TLS, /api/v2/health e /api/v2/kiosk/health. Uma leitura falhada não muda o destino.

![Ecrã de ligação renderizado em Compose com Robolectric e API de teste](connect-android.png)

Validar no dispositivo assinado arranque a frio, descoberta sem endereço guardado, alternativa com Avahi indisponível, câmara permitida e recusada, QR incorreto, mudança de IP, IP manual, autenticação, controlo exclusivo, revogação, teclado, jogos, sessão de confiança e atualizações. No Acer testar também recusa e expiração dos pedidos, áudio, Wi-Fi e energia em manutenção. A compilação não autoriza publicação.

## Reversão

Reverter apenas os componentes instalados. Para o menu, terminar novamente a sessão gráfica. A verificação recusa alterações locais desconhecidas.

```bash
cd ~/adega-connect-5
sudo python -I -B tv/scripts/connect.py rollback
bash remote/deployment/update-connect.sh rollback
```

Se o ficheiro tmpfiles foi criado nesta instalação, após a reversão da descoberta:

```bash
sudo mv /etc/tmpfiles.d/adega-connect.conf /etc/tmpfiles.d/adega-connect.conf.disabled
sudo rm -f /run/adega-connect/status.json /run/adega-connect/status.tmp
sudo rmdir /run/adega-connect
```

Retomar a sessão normal. A reversão repõe a descoberta antiga, incluindo a limitação do certificado. O IP manual continua disponível. Não fazer downgrade do Android nem apagar os dados.

## Ensaios de desenvolvimento

Passaram 31 testes Android JVM, 220 do backend, 89 de integração, 8 de implantação e 31 do ADEGA OS com GTK em X11 virtual. O subconjunto de 17 testes de descoberta também passou em Python 3.13 com certificados temporários, incluindo erro 85, CA, nome e pin incorretos. O ZXing leu o QR da captura GTK. A troca e reversão de ficheiros foram ensaiadas em pastas temporárias, com systemctl simulado no teste da descoberta. Debug e release sem assinatura de distribuição compilaram. Lint release registou 0 erros, 24 avisos e 2 sugestões. Testes instrumentados compilados, sem execução no telefone. As capturas usam ambiente virtual. Não foi feita instalação no Acer ou publicação.
