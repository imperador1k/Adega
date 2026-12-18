# O nome importa mesmo quando conheces o IP

O Remote usa a identidade privada adega.home.arpa na porta 9443. O navegador usa adega-connect.duckdns.org na porta 9445 e a confiança pública do sistema. TLS prova a identidade do servidor antes de HTTP. Valida cadeia, nome e prazo. WSS faz o mesmo antes de trocar mensagens.

Em `ui/LocalParty.kt`, `PartyTransport` pode escolher o endereço da ligação sem mudar o nome HTTPS. Em `deployment/party_diagnose.py`, `probe` abre o socket no IP privado e fornece o nome público como server_hostname. Isto permite distinguir resolução incorreta de falha de certificado. A configuração legada do verificador de descoberta em `deployment/discovery.py` trata compatibilidade específica da cadeia privada. Nunca a transponhas para o cliente público.

**Exercício** · Executa `python -B -m deployment.party_diagnose` na raiz do clone no Acer. Confirma hora e data antes de atribuir uma falha ao certificado. Não uses curl com validação desativada e não abras portas externas.
