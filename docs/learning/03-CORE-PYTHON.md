# Quem pode enviar uma ação

Em `backend/core_v2/server.py`, procura `create_app` e as rotas `/api/v2/status`, `/control/acquire` sob o mesmo prefixo e `/api/v2/actions`. Um pedido tem várias condições independentes. A identidade deve continuar ativa, a função ou delegação deve permitir a ação e a geração deve pertencer ao controlador atual.

```mermaid
sequenceDiagram
 participant App
 participant Core
 participant Ponte
 App->>Core: acquire
 Core-->>App: geração g
 App->>Core: ação com g
 Core->>Ponte: pedido autorizado
 Ponte-->>Core: resultado
 Core-->>App: confirmação
 App->>Core: heartbeat com g
 Core-->>App: posse atual ou recusa
```

Lê `ControlManager._current`, `_require` e `heartbeat` em `control.py`. A geração distingue aquisições sucessivas mesmo no mesmo telemóvel. Uma resposta perdida após a execução deixa o cliente sem saber se a operação aconteceu. Consulta o estado antes de decidir manualmente.

**Exercício** · Segue uma geração antiga depois de `release`. Localiza a comparação que evita aceitar um comando atrasado.
