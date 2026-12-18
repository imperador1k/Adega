# O ciclo da televisão

No repositório ADEGA-OS, `session.py` contém `main` e `supervise`. `launcher.py` cria `AdegaLauncher`, uma janela GTK composta com `Screen`. O ciclo gráfico processa teclas, foco e desenho. Se esperasse por DNS ou pelo NetworkManager, até o botão Cancelar deixaria de responder.

Segue `AdegaLauncher.run_job`, `adega_ui/settings.py` e `adega_ui/local.py`. Uma ação local valida a sessão, aceita apenas operações conhecidas e usa argumentos separados. A palavra-passe de uma rede nova segue via D-Bus. A gravação depende do NetworkManager. O pedido de manutenção conserva o circuito separado de `approval.py`.

Em `display_trial.py`, o processo de ensaio só mantém o modo quando recebe KEEP. Se a janela desaparecer, o fecho do canal também sinaliza a reposição. Repor depende de o monitor antigo continuar ligado.

**Exercício** · Em `tests/test_rc8.py` confirma por que uma sessão inativa nem chega a lançar um comando. Não experimentes ações de energia num computador de trabalho.
