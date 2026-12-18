# Porque a Internet pode falhar sem parar o jogo

O IP é o destino. O DNS traduz o nome. Avahi anuncia um serviço local por multicast e o NSD do Android procura esse anúncio. Um repetidor pode transportar HTTPS unicast e filtrar multicast. Um telemóvel com DNS privado pode resolver o mesmo nome de forma diferente.

Em `deployment/discovery.py` segue `ready_address`, `verified_ready` e `publish_command`. Observa os atributos TXT protocol e ipv4. O protocolo de descoberta é independente do protocolo 8 do catálogo de jogos. `data/LanDiscovery.kt` procura candidatos. O endereço guardado ajuda quando o multicast falha. Uma alteração de IP obriga a nova verificação segura.

No Acer, executa `avahi-browse -prt _adega._tcp` e `getent ahostsv4 adega-connect.duckdns.org`. Compara localmente com o IPv4 mostrado em Definições. Não publiques SSID ou IP. Um resultado vazio no primeiro comando pode significar que o serviço decidiu não anunciar uma ponte indisponível.

**Exercício** · Distingue perda do acesso externo, perda da ligação entre telemóveis e Acer, e DNS a apontar para fora. Só os dois últimos impedem necessariamente o percurso local por nome.
