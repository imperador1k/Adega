# Uma sala é uma máquina de estados

Em `afterhours/engine.py`, segue `Engine.create`, `join`, `submit`, `advance`, `score` e `board`. A sala tem identificador e passo. Saltar uma fase altera o passo. Uma resposta em atraso não deve ser interpretada como resposta à pergunta seguinte.

```mermaid
sequenceDiagram
 participant H as Proprietário
 participant E as Motor
 participant T as TV
 participant J as Jogador
 H->>E: criar com sessão OWNER
 E-->>H: sala e PIN
 T->>E: consultar ecrã local
 E-->>T: lobby e regras
 J->>E: PIN, alcunha e mascote
 E-->>J: bilhete pessoal
 H->>E: começar
 E-->>J: pergunta e passo
 J->>E: responder à sala e ao passo
 E-->>J: confirmação
 H->>E: avançar
 E-->>T: resultado público
```

O caminho inverso da TV cria uma proposta com duração de 45 segundos, sujeita à aprovação do proprietário. `Engine.view` constrói perspetivas distintas. No Impostor só o destinatário deve ver o segredo. A ausência do campo no JSON público é mais segura que esconder texto por CSS.

Num quiz com rapidez desligada, um acerto soma 100. Com o bónus ativo, a fração de tempo remanescente multiplica 50 e a parte inteira soma ao resultado. Numa estimativa podem existir vários vencedores à mesma distância. Passar exclui o voto do cálculo. Para alterar regras lê também `afterhours/guide.py` e os testes dos 12 modos.
