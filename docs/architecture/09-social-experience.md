# ADEGA v0.9 — Social Experience

Implementação incremental sobre o Core 0.6-dev e o cliente 0.8.1. As tabelas da migração 001 são reutilizadas; não se altera a estrutura nem se executa `init`.

## Comportamento

- Owner e Administrator podem iniciar/terminar um convívio, aprovar/rejeitar pedidos, revogar convidados, ativar/desativar Party Mode e remover sugestões. Não é necessário assumir o comando da televisão para gerir o convívio.
- Existe no máximo um convívio aberto. O Party Mode começa desativado; só quando ativo se pode sugerir/votar. A lista é ordenada por votos, depois data e identificador. Os votos são idempotentes e pertencem à identidade da conta ou do acesso convidado, não à sessão permanente.
- Convidados usam a app Android já configurada com o certificado da ADEGA, no modo Wi-Fi. Pedem acesso por nome e aguardam aprovação. O pedido tem um segredo aleatório, armazenado no servidor apenas como verificador SHA-256; a autorização só pode ser resgatada uma vez. Expira em 10 minutos. A sessão de convidado é limitada ao convívio e a 24 horas, o que ocorrer primeiro. Fechar completamente a app ou recriar o ecrã pode perder a sessão local do convidado; terá de pedir acesso novamente. O anfitrião pode revogar acessos antigos.
- Os convidados têm apenas SUGGEST_MUSIC, VOTE_MUSIC e VIEW_QUEUE. O autenticador permanente não aceita tokens de convidados. Não existe acesso a comandos REST ou WebSocket, controlo de energia, sessões permanentes ou gestão de convívios.
- O fim do convívio revoga sessões de convidados e invalida pedidos pendentes. Não altera sessões ou leases permanentes. A identidade do convívio é exigida em cada ação de gestão ou música para evitar operações sobre um convívio diferente.
- O anfitrião atualiza a área social de cinco em cinco segundos enquanto o separador está aberto; o convidado verifica de quatro em quatro segundos. O cliente usa a fila REST existente e não envia pedidos quando está em segundo plano. A interface tem atualização manual.
- Limites de desenvolvimento: dez pedidos de acesso por minuto por convívio, vinte pendentes/aprovados, cem pedidos totais e cem sugestões totais por convívio. Os nomes são declarados pelos próprios convidados, não identificações verificadas. Não expor as portas a redes públicas. Ainda não existe proteção completa contra abuso ou flooding de uma rede hostil.
- O certificado local e IP continuam inalterados. A lista de músicas é interna; não inicia reprodução, não pesquisa no Spotify e não representa a fila do Spotify. QR permanente, descoberta e integração musical ficam para a fase seguinte. Não há notificações push.

## API

`GET /api/v2/social`: estado, com Bearer permanente ou convidado. Pedidos e convidados visíveis apenas aos anfitriões.

`POST /api/v2/social/start`: permanente, `title`.

`POST /api/v2/social/host`: permanente, `gathering_id`, `action` (`party` com `enabled`, `end`, `approve`, `reject`, `revoke`, `remove_music` com `target_id` conforme necessário).

`POST /api/v2/social/request`: público na LAN, `display_name`, devolve `request_id`, `handle`, `state`.

`POST /api/v2/social/redeem`: público na LAN, `request_id`, `handle`, devolve estado; se aprovado, emite token de convidado uma única vez. Não repetir automaticamente operações com efeitos se a resposta se perder.

`POST /api/v2/social/music`: Bearer, `gathering_id`, `action` (`suggest` com `title` e `artist`; `vote` com `target_id`).

`POST /api/v2/social/guest/logout`: Bearer de convidado.

`GET /api/v2/health`: acrescenta `social: true`; versão do protocolo de controlo permanece 0.6-dev.

## Instalação

Extrair patch sobre a raiz do projeto Windows v0.8.1. Manter certificado e dependências Gradle existentes. No Acer guardar cópia de `~/adega-pilot-v06/backend/core_v2/server.py`, parar `adega-secure-lan.service` e `adega-core.service`, transferir `server.py` e `social.py` para essa pasta e iniciar ambos os serviços. Não executar init nem regenerar certificado. Confirmar saúde HTTPS. Compilar APK debug e atualizar o dispositivo com Android Studio. Instalar o mesmo APK configurado no segundo telemóvel para o teste de convidado. Não partilhar passwords permanentes.

## Reversão

Terminar convívio antes de reverter, para revogar os convidados. Parar os serviços, restaurar server.py da v0.8.1, reiniciar ambos e restaurar os três ficheiros Android alterados da versão anterior. A tabela de convívios e histórico permanece na base de dados. Não apagar base de dados.

## Validação

Testes de domínio em SQLite temporário: `python -m unittest backend.tests.test_social -v`. Testes HTTP: `python -m unittest backend.tests.test_social_http -v` no ambiente virtual com Flask. Não executar testes sobre a base de dados real. Compilação Android e teste entre dois dispositivos requerem o ambiente do utilizador.
