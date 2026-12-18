# Uma ligação persistente também pode falhar

Compara `afterhours/live.py` e `afterhours/static/play.js`. O navegador abre WSS, apresenta o bilhete e recebe a sua vista. O servidor usa Ping e Pong para detetar uma ligação partida. Na sala de espera pode verificar alterações com menos frequência. A indicação de presença é aproximada e não determina autorização.

Ao regressar de segundo plano, `resume` invalida a ligação anterior. `recover` pede o estado corrente antes de voltar ao canal. O contador epoch evita aplicar respostas de uma ligação antiga. A submissão continua a ser um pedido HTTP distinto. Se o servidor já recebeu a resposta, o jogador deve recuperar a indicação de receção sem reenviar.

O painel Android nativo usa consultas HTTPS. Distingue este percurso do WebSocket do touchpad. As cadências e os riscos são diferentes.

**Exercício** · Desenha uma linha temporal com uma perda de rede logo após enviar uma resposta. Em `simulate.py`, procura o fecho e reabertura de um único ws. Qual é o campo que prova a receção anterior?
