# Arranque automático do ADEGA Remote Web (piloto)

Requer o ensaio HTTPS manual bem-sucedido e o certificado público instalado em ~/.adega-web-tls. Não altera Android, Core, TLS original, descoberta, router ou DuckDNS. A aplicação web ainda usa o servidor de desenvolvimento Flask; este serviço é para ensaios locais, não uma publicação de produção. O supervisor reutiliza a seleção de IPv4 privado do Core, reinicia o processo quando o endereço ou os ficheiros TLS mudam, e não publica DNS automaticamente.

## Instalar (conta pessoal, sem sudo)

Terminar primeiro o servidor manual com Ctrl+C na sua própria consola. Confirmar que a porta 9445 está livre com ss -ltnp 'sport = :9445'. Se estiver ocupada por outro serviço, não avançar.

```bash
cd ~/adega-web-remote
git fetch origin feature/adega-web-autostart
git switch --create feature/adega-web-autostart --track origin/feature/adega-web-autostart
~/adega-pilot-v06/.venv/bin/python -B -W error::ResourceWarning -m unittest discover -s tests -p 'test_web*.py' -v
mkdir -p ~/.config/systemd/user
install -m 0644 deployment/adega-remote-web.service ~/.config/systemd/user/adega-remote-web.service
systemctl --user daemon-reload
systemctl --user enable --now adega-remote-web.service
```

Não sobrescrever uma unidade existente sem a rever. Verificar journalctl --user -u adega-remote-web -n 40 --no-pager e loginctl show-user "$USER" -p Linger. O estado active do supervisor não prova prontidão do filho: testar TLS com curl --resolve adega-connect.duckdns.org:9445:IP_PRIVADO https://adega-connect.duckdns.org:9445/api/v2/kiosk/health sem -k. Testar também a página /. Confirmar renovação automática do acme.sh antes de instalar um agendamento adicional: systemctl list-timers --all; systemctl --user list-timers --all; crontab -l (se disponível). O --install-cert anterior guarda os caminhos para futuras renovações; o supervisor observa alterações nos ficheiros. Não executar renovação forçada para testar.

## DNS
O utilizador não pretende publicar o IP temporário do hotspot. Deixar o registo atual intacto. Na rede definitiva, reservar IP DHCP no router, preferir uma entrada DNS local adega-connect.duckdns.org -> IPv4 privado reservado; em alternativa, testar atualização DuckDNS para IPv4 privado e a proteção DNS rebinding do router. Não abrir portas WAN, não usar IP público, não desativar globalmente a proteção DNS rebinding. Validar o URL no Safari antes de ativar o botão Vercel. 

## Reversão
systemctl --user disable --now adega-remote-web.service
Não interfere com os serviços existentes. Os novos testes estão preparados, não executados pelo autor.
