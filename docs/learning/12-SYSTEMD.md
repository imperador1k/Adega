# Do ficheiro de unidade ao processo em execução

Na conta imperador1k, consulta o estado com estes comandos de leitura.

```bash
systemctl --user show adega-remote-web -p ActiveState -p SubState -p WorkingDirectory -p DropInPaths
systemctl --user is-active adega-kiosk-core
systemctl --user is-active adega-kiosk-tls
systemctl --user is-active adega-discovery
```

`deployment/adega-remote-web.service` arranca `deployment.web_autonomous` através do Python do ambiente virtual. Um drop-in é um fragmento que altera parte da unidade. Aqui, 96 define o novo diretório depois de 95. As bibliotecas continuam na integração 90. daemon-reload atualiza as definições do gestor. O processo passa a usar as novas definições quando é reiniciado.

**Exercício** · Compara a função activate de `deployment/rc8.sh` com os comandos acima. Explica por que o instalador espera também por HTTPS. Um processo pode estar ativo e ainda não aceitar ligações.
