# Ensaio RC8

Revisões de código e procedimento no [manual](RC8-INSTALLATION.md). Os resultados descrevem um ambiente Linux isolado. Nenhum ensaio atuou sobre o Acer, a rede da adega ou a distribuição oficial.

## Testes executados

| Área | Resultado | Alcance |
|---|---|---|
| Android | 41 testes, 0 falhas, 0 ignorados | JUnit e Compose com Robolectric, incluindo navegação, foco, sessão, revogação, recuperação, autorização e atualização |
| Compilação Android | Debug e release sem assinatura concluídas, código de instrumentação compilado | aapt confirmou pt.adega.mobile, 1.0-rc8, 10. Lint debug terminou com 0 erros, 26 avisos e 4 sugestões |
| Python | 111 testes em tests, 220 em backend/tests, 8 em tools/deployment-checks | API, identidade, controlo, TLS, entrada, autorização, pontuação, reinício e instalação |
| Conteúdos | 193 válidos, 12 modalidades | Validação de catálogo e testes de fases. Sem novas perguntas |
| GTK em Xvfb com xfwm4 | 67 testes em cada uma das resoluções 1280×720, 1366×768 e 1920×1080 | 24,189 s, 19,875 s e 22,075 s por execução respetivamente. São repetições da mesma bateria |
| Política e atualização GTK | Testes de seleção da regra em Node VM, escrita, colisão, adulteração e remoção em pasta temporária | Bases c285a73, 02cd3fa e 805bb88 recuperadas por Git. Verificação de 43 ficheiros de destino |
| Serviço web | check, install, verify, adulteração rejeitada, rollback e novo check | HOME descartável, cópia SQLite e hashes reais. Conta, ip, systemctl e curl substituídos por duplos |
| Portal | Build Vite, 2 testes Node e 3 testes Python | Chromium 320, 390 e 1366 px, 12 jogos, 3 guias, FAQ, ligações internas, existência do link de download e largura |
| Distribuição | manifesto local código 3, 2 228 839 bytes, SHA-256 correspondente | Comparação do ficheiro compilado. Sem pedido de publicação nem validação de uma assinatura RC8 |

### O que falhou inicialmente

O novo campo display alterou a resposta de rejeição de uma proposta. O teste passou a exigir explicitamente display falso sem TV. No teste de integração Compose, Começar podia permanecer desativado depois de Jogar também. A lista do anfitrião passou a refletir a resposta do servidor na mesma sala e passo. O ensaio final inclui uma só entrada, resposta voluntária de passagem enviada uma única vez, pausa e retoma. A leitura de recuperação antes do próximo heartbeat é verificada sem enviar ações.

### Integração e desempenho

O teste PartyLoopbackTest ligou o componente Compose ao Core e motor reais através de um adaptador Python HTTPS com certificado efémero. Verifica o fluxo do painel. Não testa a pilha de rede Android em hardware. Noutro ensaio, Chromium usou a interface local, Core temporário e transporte de TV com certificado de teste confiado no perfil isolado. Percorreu proposta, aprovação, entrada por URL com fragmento, resposta, interrupção de rede do navegador, regresso, recarregamento, resultado, pódio e criação no painel web. A saúde da ponte foi simulada. Não foi uma leitura ótica do QR nem uma partida entre três dispositivos físicos.

`python -B -m afterhours.simulate` usou HTTPS, WSS, sessões reais de teste, rejeição de ações sem autorização, PIN inválido, remoção, entradas e respostas concorrentes, pausa, retoma, quebra e regresso de um socket, pódio, revanche e restauro de lobby após reinício do servidor.

| Jogadores | Atraso adicional REST | Duração do cenário | Pico RSS do processo |
|---:|---:|---:|---:|
| 4 | 50 ms | 4,22 s | 48,4 MiB |
| 8 | 100 ms | 5,35 s | 61,2 MiB |
| 12 | 150 ms | 6,61 s | 71,0 MiB |
| 20 | 250 ms | 10,02 s | 84,4 MiB |

O atraso foi dividido entre envio e regresso de pedidos REST. Os WebSockets não tiveram esse atraso artificial. Pico cumulativo do processo com servidor e clientes. Os tempos não representam latência do touchpad, consumo isolado do motor, velocidade de adesão humana ou melhoria percentual face à RC7.

## Como repetir em laboratório

Usa clones separados da instalação real, portas de loopback livres, ambiente Python com dependências de desenvolvimento dos serviços, JDK e SDK preparados. Os ensaios que usam a porta 8766 devem correr sequencialmente.

```bash
# Adega
python -B -m unittest discover -s tests
python -B -m unittest discover -s backend/tests
python -B -m unittest discover -s tools/deployment-checks
python -B -m afterhours.manage validate
python -B -m afterhours.simulate
ADEGA_LOOPBACK_PYTHON="$(command -v python)" bash gradlew --max-workers=2 testDebugUnitTest assembleDebug assembleRelease compileDebugAndroidTestKotlin lintDebug
# ADEGA-OS
cd ../ADEGA-OS
python -I -B scripts/deploy.py source
node scripts/test-policy.cjs
for size in 1280x720 1366x768 1920x1080; do SIZE="$size" sh scripts/test-x11.sh || break; done
# Adega-Website
cd ../Adega-Website
npm ci
npm run build
node --test release.test.mjs
python -B -m unittest discover -s scripts
```

As capturas de cenários de festa, o ensaio Chromium e o HOME descartável do instalador usaram dados e controladores externos de laboratório. Os comandos acima reproduzem as suítes versionadas.

## Validação pendente

- S22 Ultra e RC8 assinada, atualização sem perda de dados, TalkBack, escala de texto aumentada, câmara, teclado real, perda de Wi-Fi, troca de IP, expiração da posse e retoma após suspensão. Não foi executado connectedAndroidTest.
- Safari físico, bloqueio prolongado, regressar ao mesmo separador, rede sem uplink e certificados reais. As chamadas de laboratório foram locais. Não se desligou uma WAN física.
- Acer, diálogo de energia, efeitos reais de logind e Polkit com sessão X11 e SSH, Wi-Fi WPA2 ou WPA3 pessoal, persistência de perfil próprio, HDMI, jack, corrente, som com paplay e comportamento da tampa. As operações destrutivas foram intercetadas.
- PowerShell, Build Tools 36.0.0 para assinatura e ADB não foram executados. O build de laboratório usou SDK 37. Não houve ensaio contínuo de uma noite nem medição de frames no hardware final.

[Galeria e origem das capturas](rc8/README.md)
