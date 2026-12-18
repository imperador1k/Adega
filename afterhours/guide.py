"""Public instructions. Never include a drawn card, correct answer or role."""
from .engine import FLOW, MINIMUM
from .catalog import TITLES

RULES = {
 'quiz': ('?', 'Responde antes do fim do tempo. Por exemplo, escolhe a capital certa.', '100 pontos por acerto. O bónus opcional dá até mais 50.'),
 'music': ('♫', 'Ouve ou lê a pista e identifica a sequência ou o intérprete.', '100 pontos por acerto e até 50 de rapidez se ativada.'),
 'spy': ('◈', 'Vê o teu papel em privado. Dá uma pista, como «frio», e vota no suspeito.', '100 pontos para quem desmascarar o impostor em grupo ou para os impostores que escaparem.'),
 'likely': ('◎', 'Votem em quem melhor combina com a pergunta, por exemplo, quem chegaria primeiro.', 'A maioria decide a escolha. Sem pontos.'),
 'never': ('◇', 'Responde em privado a uma experiência, como perder o último autocarro. Podes passar.', 'Só há totais com três votos. Sem pontos.'),
 'anonymous': ('✎', 'Escreve uma frase sem assinar, por exemplo, um lema da casa. Vota noutra resposta.', '50 pontos por voto recebido.'),
 'court': ('⚖', 'O acusado e a defesa improvisam um argumento, por exemplo, sobre a última fatia. A plateia vota.', 'O veredicto depende da votação. Sem pontos.'),
 'five': ('5', 'Diz três exemplos em cinco segundos, como três frutas. O anfitrião valida.', '100 pontos se o anfitrião confirmar.'),
 'laugh': ('☺', 'Quem for escolhido improvisa uma cena, como um anúncio. Os outros votam.', '100 pontos para o intérprete se o primeiro voto vencer por maioria.'),
 'wheel': ('✦', 'A roda escolhe quem improvisa, por exemplo, um brinde. Podes passar.', 'O objetivo é participar. Sem pontos.'),
 'forbidden': ('×', 'Dá pistas à tua equipa sem dizer as palavras proibidas. Por exemplo, descreve um objeto pelo uso.', '100 pontos para a equipa se o anfitrião validar.'),
 'final': ('★', 'Alterna entre modalidades, por exemplo, quiz e mímica. Segue a regra de cada ronda.', 'Vence a maior soma dos pontos dos minijogos.')
}

def guide(game):
    symbol,rule,score=RULES[game]
    return dict(symbol=symbol, rule=rule, score=score, minimum=MINIMUM.get(game,1),
                timed=game=='final' or any(stage in ('write','vote','answer') for stage,_ in FLOW[game]))

def guides(cards):
    return {g:dict(guide(g),categories=sorted({c['category'] for c in cards if g in ('final',c['game'])}),
                   difficulties=sorted({c['difficulty'] for c in cards if c.get('difficulty') and g in ('final',c['game'])}))
            for g in TITLES}
