# Reconstruir um incidente com dados mínimos

Começa pela hora do sintoma. No Perfil Android, o proprietário pode filtrar ocorrências e copiar o resumo do comando. O histórico é volátil, limitado a 32 entradas, e suprime repetições consecutivas. É um registo de transições, não uma contagem de todos os pacotes perdidos.

Em ADEGA-OS, abre Definições → ADEGA Connect para o estado atual. Na conta de manutenção, na raiz do clone ADEGA-OS, executa o seguinte.

```bash
python -I -B scripts/rc8_report.py
python -I -B scripts/rc8_report.py --service adega-remote-web --errors
```

O script usa o journal do arranque atual, no máximo 16 entradas por serviço. SYS-3 corresponde à prioridade err e SYS-4 a warning. Não exporta mensagens, nomes de jogadores, argumentos ou credenciais. A rotação do journal continua a cargo do sistema. Uma falha TLS requer verificar relógio e identidade. AUTH exige rever a sessão. LEASE indica que deves voltar a consultar a posse do comando.

**Exercício** · Lê test_journal em `tests/test_rc8.py`. Acrescenta localmente uma propriedade arbitrária ao objeto de teste. Confirma que não aparece no texto.
