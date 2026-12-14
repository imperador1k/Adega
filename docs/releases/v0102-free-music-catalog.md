# ADEGA v0.10.2 — Free Music Catalog

Substituição da pesquisa Spotify Web API por MusicBrainz (metadados públicos, utilização não comercial). A aplicação Spotify Free instalada no Acer permanece independente. Não há reprodução automática, capas nem associação garantida a faixas Spotify. O catálogo é consultado apenas por título/artista; o resultado selecionado segue o fluxo de sugestões e votação já existente. Os dados enviados ao serviço externo são os termos de pesquisa, sem tokens ADEGA, nomes de convidados ou identificadores de convívio. A pesquisa manual permanece disponível.

## Instalação

Pré-requisitos: backend v0.9.9 (ou v0.10.1), Android v0.10. O instalador verifica o hash do servidor conhecido, não altera a base de dados e guarda a versão anterior. Executar na conta imperador1k, sem sudo, com sessão kiosk ativa.

1. `bash install_music_catalog.sh stage` (não altera serviços).
2. `cd ~/adega-pilot-v06; .venv/bin/python -m backend.core_v2.music_catalog search "Daft Punk"`.
3. Se a pesquisa responder, `bash ~/adega-v0102-patch/install_music_catalog.sh activate`.
4. Confirmar `curl http://127.0.0.1:8766/api/v2/health` (music_catalog true).
5. Extrair o ZIP no projeto Android, compilar e instalar. Na área Social, ativar Party Mode e pesquisar. Convidados precisam de SUGGEST_MUSIC.

A integração Spotify anterior não é necessária. Pode ser revogada no Developer Dashboard; não partilhar o Client Secret. O ficheiro privado anterior é mantido, não utilizado pela nova versão.

## Limites e testes

10 resultados no máximo, cache de 10 minutos (128 pesquisas), uma consulta externa de cada vez e intervalo mínimo de 1,1 s. Recuo em caso de 429/503. Validação de acesso antes e depois da consulta. Sem bloqueio da transação SQLite durante a consulta externa. Identificação User-Agent da aplicação. Para uma distribuição mais ampla, acrescentar contacto de manutenção à identificação e rever termos do serviço.

Nove testes Python executados com respostas simuladas e SQLite real; todos passaram. Flask e compilação Android não disponíveis no ambiente de desenvolvimento. Acesso à API real, UI e instalador systemd por validar no equipamento. Reversão: `bash install_music_catalog.sh rollback`, restaurar os três ficheiros Android a partir da v0.10.
