# Publicar a Beta com um commit

A ativação é local, num único PC Windows de confiança. Cada commit elegível na branch `beta/sofa` autoriza o envio do código para o respetivo GitHub e, após os testes, a publicação pública do artefacto assinado na Beta. Isto inclui o código Python do OS. O assunto do commit aparece nas notas públicas. Nunca incluas informações privadas. Usa outra branch para trabalho experimental. Só o Website recebe uma atualização automática de main. A distribuição estável continua manual.

## Primeira configuração

Usa os clones irmãos Adega e ADEGA-OS com Git HTTPS, identidade global de Git e credenciais que funcionem sem interação. Começa com Adega em feature/commit-beta e ADEGA-OS na revisão PS2 31ff009 ou uma descendente revista. O publicador clona o Website automaticamente. Mantém o PC ligado até terminar. São necessários PowerShell 7.4+, Python 3.11+, Git for Windows com OpenSSL, GitHub CLI autenticado com acesso aos três repositórios e Actions, JDK compatível, SDK Android com plataforma 37 e Build Tools 36+, Node.js 24 e npm. Confirma que as regras GitHub permitem o envio normal para main do Website e a integração Vercel está ativa. Não desatives proteções para resolver um erro.

Na pasta dos projetos, com os repositórios limpos, executa uma vez:

```powershell
gh auth status
.\Adega\tools\commit-beta\Install.ps1 -EnableBeta
```

Usa também -SeparateKeyPassword se o alias adega-release tiver uma palavra-passe própria. Introduz as frases só no Windows. O instalador verifica a assinatura de prova de system10. O certificado Android e o APK são verificados na primeira compilação Android. O instalador cria beta/sofa nas duas pastas e instala hooks locais sem substituir hooks existentes. O publicador e as credenciais cifradas ficam em %LOCALAPPDATA%\ADEGA-Beta. O Windows protege as credenciais com DPAPI no perfil do utilizador. Processos que corram nessa mesma conta podem usá-las. Não executes código ou builds de terceiros nessa conta. Não copies esta pasta para o Git nem para pastas sincronizadas. Mantém os backups das chaves cifrados separadamente.

## Acer e telemóvel

Depois de confirmares que o Acer está livre, com a sessão da televisão aberta e a RC9.1 operacional, usa a conta de manutenção por SSH. O comando seguinte valida o script, roda a chave pública se ainda for a anterior, guarda uma cópia e ativa o temporizador. Não altera o modo de instalação.

```powershell
.\Adega\tools\commit-beta\Acer.ps1 -Acer (Read-Host 'Nome ou IP Tailscale do Acer')
```

No Remote, como proprietário, escolhe Atualizações da ADEGA → Canal beta. Para validar a primeira subida escolhe Procurar no Acer, Transferir no Acer e Autorizar instalação no Acer. Confirma na TV o regresso ao menu e os jogos. Depois seleciona Instalação automática na janela de manutenção e confirma. O agente consulta normalmente de seis em seis horas, com novas tentativas após erros. A instalação depende da janela configurada (por omissão 04h–06h locais), alimentação elétrica, inatividade, serviços saudáveis e ausência de partida. Não é instantânea. O manifesto do OS expira ao fim de 30 dias. Se expirar, prepara um novo candidato do OS antes de outra distribuição. A reversão de software continua disponível no Remote.

Seleciona também Beta nas atualizações da própria aplicação Android. É uma escolha independente. A aplicação consulta no arranque, normalmente uma vez por dia. Pode procurar manualmente no perfil e o utilizador confirma a instalação Android.

## Trabalho diário

Abre a pasta pretendida no VS Code, confirma beta/sofa, prepara os ficheiros e faz Commit. Não é preciso sincronizar. São aceites alterações em app/, gradle/ e .kts do Android, e em launcher.py, kiosk_remote.py ou adega_ui/ do OS. Alterações apenas ao Core ou documentação não publicam. Usa commits lineares, sem amend, merge ou rebase nesta branch. Não incluas ROMs, BIOS ou dados locais. O mecanismo de distribuição pressupõe commits teus de confiança.

Um processo local em segundo plano usa uma cópia do commit, reserva a versão contra o histórico publicado e o contador local, cria metadados numa branch ci/, espera pelos testes GitHub, assina localmente e valida o site. Cria uma branch review/ no Website e aguarda o segundo conjunto de testes. Se o commit ainda for atual e a main não tiver avançado, envia a atualização sem force e acompanha a validação HTTPS. O VS Code conserva os ficheiros de trabalho. O versionCode gerado só aparece na cópia de compilação. As branches ci/ e review/ ficam para auditoria. O gestor bloqueia trabalhos simultâneos neste PC. Não combines com outro publicador automático.

## Diagnóstico e interrupção

O commit local pode ser bem-sucedido mesmo que o processo de distribuição falhe. Consulta o último registo em PowerShell:

```powershell
$dir = "$env:LOCALAPPDATA\ADEGA-Beta"
Get-ChildItem "$dir\*.log" | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content -Tail 25
```

Se o PC ficar offline ou os testes falharem antes da publicação, corrige a causa e repete o último trabalho apenas após confirmar que não foi publicado nem continua a correr. Escolhe Adega ou ADEGA-OS.

```powershell
python -IB "$env:LOCALAPPDATA\ADEGA-Beta\beta.py" enqueue ADEGA-OS
```

Se a verificação posterior ao envio para main falhar, verifica a Vercel e os manifestos antes de repetir. Uma publicação já enviada pode ter chegado aos clientes. Não reutilizes códigos nem sequências.

```powershell
.\Adega\tools\commit-beta\Install.ps1 -Disable
```

Desativa os hooks e o sinal de autorização para novos envios. Um envio já iniciado pode terminar. As credenciais cifradas permanecem no perfil. Para as remover, elimina apenas os ficheiros .dpapi dessa pasta depois de os trabalhos terminarem. Mantém os contadores. Para parar a instalação automática no Acer, escolhe Apenas verificar no Remote.

## Remote Web e After Hours no Safari

Em beta/sofa, os ficheiros estáticos de web_remote/ e afterhours/static/ no Adega acionam a validação de serviços e a distribuição pelo agente do Acer. Os dois sites continuam locais. Reabre o Safari após a instalação. Alterações à API ou ao motor exigem uma publicação coordenada manual. Um commit apenas web não reserva números Android. Se incluir também a aplicação, os dois fluxos precisam de passar antes do envio conjunto. Aguarda a conclusão antes de outro commit, pois uma revisão ultrapassada é cancelada.

A Beta acumula OS e Web a partir do último pacote assinado válido. Se o manifesto anterior expirou ou inclui componentes adicionais, prepara uma nova base OS e Web manualmente antes de retomar. Para atualizar um publicador já instalado, sem trabalhos em curso e com ambas as branches beta/sofa selecionadas, executa na pasta dos três projetos:

    .\Adega\tools\commit-beta\Install.ps1 -Disable
    .\Adega\tools\commit-beta\Install.ps1 -EnableBeta -ReuseCredentials

O parâmetro -Automatic de Acer.ps1 confirma a Beta, solicita o modo automático e prepara a RC10 se necessário. Não pede instalação imediata. A deteção dos comandos refere-se aos dispositivos js visíveis por SSH, não confirma acesso do kiosk.
