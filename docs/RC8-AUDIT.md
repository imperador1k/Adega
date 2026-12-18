# Auditoria de integração

Bases analisadas antes da edição em feature/adega-party-final. Adega 7f3db0b, ADEGA-OS 805bb88 e Adega-Website d9b88a1. Foram comparados o manual coordenado anterior, serviços, instaladores, fluxos Compose, GTK, autorização e distribuição. Não existiu observação direta da instalação física.

## P0 · Continuidade e autoridade

- Uma falha da ligação de entrada não permite deduzir se um clique foi executado. O cliente fecha a entrada contínua, descarta a intenção antiga e recupera por leituras de estado. As novas tentativas curtas de 1,2, 2,4 e 4,8 segundos complementam o ciclo de 10 segundos. Não concedem nova posse. As recusas de autorização continuam vinculativas. Uma alteração de IP só é aceite após reconhecimento do Acer e confirmação autenticada. A razão concreta de cada falha observada no S22 Ultra continua por medir.
- A autorização de manutenção bloqueava operações domésticas. A regra nova permite energia, controlo de rede e perfis próprios ao utilizador local ativo em seat0. O adaptador verifica X11 e restringe argumentos. Os botões GTK pedem confirmação. Não há sudo novo nem endpoint de energia no motor. Polkit autoriza a sessão, não distingue aplicações dessa sessão nem a origem física ou remota de teclas injetadas no X11. Um utilizador autorizado a controlar o ambiente gráfico pode navegar nos diálogos. Mantém o browser restrito e não atribuas o comando indiscriminadamente.
- A atualização respeita o diretório real, a árvore RC7 e o histórico de overrides. O instalador verifica conteúdo, serviço e integridade, recusa sala aberta e evita reescrever bases de dados. A política instala-se separadamente com rejeição de colisões.

## P1 · Estados desatualizados e falhas parciais

- No ensaio de criação, o anfitrião sentado como jogador podia ficar com a lista anterior e o botão de início desativado. A resposta de entrada atualiza a lista apenas na mesma sala e passo. Há um teste de integração que joga, passa, pausa e retoma. A sessão de jogador vive em memória. O encerramento do processo Android pode exigir nova entrada.
- A TV aberta e uma simples consulta do menu pareciam iguais ao servidor. O cabeçalho local da janela estabelece uma janela de presença de cinco segundos. Os jogadores usam o último contacto com bilhete ou Pong por 35 segundos. Ausência de sinal não expulsa. Os contadores agregados ficam nas vistas de gestão e TV. O número de submissões inclui quem passou.
- O cliente web podia falhar antes do primeiro desenho ao ler armazenamento bloqueado. Agora degrada para memória. Há orientação para erros de PIN, recuperação e tempo limite no painel web. Evita repetir ações depois de perder a confirmação.

## P2 · Interface e recursos

Nova hierarquia de criação, espaçamento, teclado e alvos de seleção de 52 dp no fluxo de jogo. Não foi feita uma certificação de acessibilidade de todas as vistas. O canal dos jogadores verifica fases estáticas com espera de 450 ms em vez de 220 ms. Os pedidos de gestão Android continuam em HTTPS, com maior intervalo em repouso ou falha. Sem dependências novas na aplicação. A política de áudio segue a saída predefinida do PulseAudio ou da compatibilidade PipeWire. A troca automática após perder HDMI depende do servidor de som. O comando não inventa uma percentagem quando o Core não fornece uma leitura.

## P3 · Próximas medições

Medir perda de pacotes, tempo do toque à imagem e memória ao longo de uma noite. O sinal fraco do uplink não mede a ligação local do telefone ao Acer. Medir a LAN em separado. Considerar leitura de volume autenticada na ponte, acessibilidade com TalkBack e eventos de alteração de rede no Android depois dos ensaios. Evitar novos serviços permanentes antes de medir. O painel avançado Android cobre o comando. Na TV, a vista pública é ADEGA Connect e os registos técnicos ficam na conta de manutenção para evitar exposição na sala.

## Energia e áudio no Acer

Preservar /etc/X11/xorg.conf.d/99-adega-display.conf e as opções logind existentes. O timeout de 600 segundos observado é compatível com a perda de imagem descrita. Não há ciclo xset nem substituição da política global. Testar com corrente, tampa fechada, 15 minutos sem interação, TV desligada e ligada novamente e ensaio de modo sem confirmação. Uma falha do cabo ou ausência do monitor antigo pode impedir reposição.

Em Som escolhe a saída HDMI ou analógica que o servidor anunciar. Usa Testar som com volume baixo. Nem todos os perfis expõem simultaneamente HDMI e jack. Para ouvir também a PS2 ligada por AV, usa uma saída de auscultadores ou de áudio compatível da televisão para as colunas ativas. O jack do Acer não recebe o som da PS2.
