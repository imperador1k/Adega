# Onde corre cada parte

Segue uma ação concreta, abrir o Spotify. O Android envia uma intenção, o Core verifica a identidade e quem detém o comando, e a ponte entrega a ação à sessão gráfica. A aplicação abre no Acer. O site de distribuição pode estar indisponível durante toda esta sequência.

```mermaid
flowchart LR
  A[Remote] -->|HTTPS e WSS privados| C[Core]
  C --> B[kiosk_bridge.py]
  B --> T[GTK e aplicações]
  T -->|pedidos locais| P[Remote Web e Party Engine]
  A -->|HTTPS 9445| P
  I[Safari] -->|HTTPS e WSS| P
  P -->|auth/me| C
  P --> D[(SQLite da festa)]
  W[Website público] -->|APK e manifesto| A
```

O arranque tem dois caminhos independentes. LightDM inicia a sessão gráfica, que passa por `session.py`. O gestor systemd da conta de manutenção mantém os serviços de utilizador. É possível ter um processo HTTP ativo sem uma janela utilizável. Verifica a ponte antes de culpares o Wi-Fi.

**Exercício** · Abre `deployment/adega-remote-web.service` e identifica o diretório inicial. Compara com o WorkingDirectory do capítulo 12. Explica porque editar um clone Git não muda o serviço.
