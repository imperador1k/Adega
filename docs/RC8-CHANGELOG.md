# ADEGA RC8 · Stability, Usability & Experience

Candidato privado para ensaio. A distribuição permanece no código 3.

[Instalar e reverter](RC8-INSTALLATION.md) · [Auditoria](RC8-AUDIT.md) · [Resultados](RC8-TEST-REPORT.md) · [Capturas](rc8/) · [Anfitrião](RC8-HOST.md) · [Convidados](RC8-GUEST.md) · [Aprender](learning/)

| Situação na RC7 | Alteração na RC8 |
|---|---|
| O comando podia aguardar pelo próximo ciclo normal após uma falha | Tentativas de leitura com intervalos limitados, identificação de falhas TLS e revalidação após mudança de endereço |
| Pouca informação sobre o último contacto | Perfil com última confirmação, reconexões e relatório filtrável para OWNER |
| Muitas escolhas simultâneas na criação | Quiz rápido de cinco rondas ou percurso em três etapas com regras, mínimo, opções aplicáveis e revisão |
| O anfitrião podia perder a referência ao seu lugar ao navegar | Bilhete em memória durante a sessão, gestão e participação na mesma área |
| Era difícil saber se a TV estava a acompanhar | Presença recente do ecrã, lugares com sinal e total de respostas sem revelar o conteúdo |
| Uma perda de rede provocava tentativas a intervalo fixo no navegador | Espera progressiva, regresso pelo mesmo separador e tratamento de armazenamento de sessão indisponível |
| Operações correntes exigiam a conta de manutenção | Confirmações gráficas locais, perfis próprios via NetworkManager e autorização limitada a ações específicas |
| Trocar de ecrã podia deixar a TV sem imagem | Teste com confirmação e tentativa de reposição em 15 segundos, sinal de despertar na deteção de monitor com corrente |
| Dúvidas entre o QR da aplicação e o da sala | Guias por dispositivo e perguntas frequentes no portal |

Mantêm-se as 12 modalidades e os 193 conteúdos JSON. A RC8 não exige outro daemon, biblioteca de jogos, alteração do esquema SQLite ou serviço externo durante uma partida. A atualização não toca nas políticas de tampa, suspensão ou bateria crítica.

![Gestão de sala](rc8/live-room.png)
![Sala na TV](rc8/lobby.png)
