# Ensaio de continuidade no Android

A distribuição usa o mesmo identificador e o mesmo certificado em todas as versões. Cada novo binário para distribuição exige um código superior. O candidato 3 chama-se 1.0-rc1. Não o reconstruas com o mesmo código para o substituir.

## Confirmar o certificado anterior

Usa o ficheiro original da versão de confiança anterior ou um telefone onde ela ainda esteja instalada. Com um único dispositivo autorizado ligado e as Build Tools e platform-tools no PATH, executa em Bash antes de atualizar.

```sh
adb devices
BASE=$(adb shell pm path pt.adega.mobile | tr -d '\r' | sed -n 's/^package:\(.*\/base.apk\)$/\1/p')
test -n "$BASE" && adb pull "$BASE" anterior.apk
aapt2 dump badging anterior.apk | head -1
apksigner verify --verbose --print-certs anterior.apk
```

Confirma que é a versão anterior esperada. Usa a linha **certificate SHA-256 digest**. A chave pública, o hash do ficheiro e o certificado TLS do Acer são valores distintos. Se o telefone já tem o candidato 3, usa uma cópia preservada do APK anterior. Nunca uses o próprio candidato para estabelecer a referência inicial.

## Preparar uma versão real posterior

1. Revê o maior código já publicado ou distribuído para testes. Incrementa o código no Gradle e escolhe o nome da nova versão real. Conserva o identificador, as preferências, os nomes das chaves Android Keystore e o formato da sessão, ou testa uma migração explícita.
2. Inclui as novidades reais em `docs/releases/notes/<versionCode>.txt`, em português, antes de gerar o APK. O website seleciona o ficheiro pelo código extraído do binário. Executa a validação Android antes de assinar localmente.
3. No telefone de teste com o código 3, confirma o certificado, inicia sessão de confiança e escolhe uma sensibilidade e uma preferência tátil reconhecíveis. Anota o nome da conta, o registo de dispositivo reconhecido pelo anfitrião e o estado de confiança. Não copies tokens, identificadores privados ou credenciais para relatórios.
4. Captura a referência local antes e depois com o comando seguinte.

```sh
adb shell dumpsys package pt.adega.mobile | grep -E 'versionCode=|versionName=|firstInstallTime=|lastUpdateTime=|userId=|appId='
```

5. Antes de publicar, testa no equipamento de ensaio a atualização sobre o código 3 com `adb install -r "$APK"`. Nunca uses desinstalação, limpeza de dados ou downgrade. Confirma novo código, mesma primeira instalação, mesmo UID, preferências preservadas e reconhecimento do mesmo dispositivo. Reinicia a aplicação e confirma a recuperação da sessão sem nova palavra-passe nem novo emparelhamento. O UID por si só não comprova continuidade da identidade. Confirma no Acer que não foi criado outro dispositivo. A posse temporária do comando pode expirar normalmente.
6. Reserva um segundo telefone no código 3 para o ensaio integrado depois da publicação autorizada. A aplicação consulta a origem de produção fixa. Uma pré-visualização Vercel não chega a esse cliente. Em Perfil, procura atualizações, adia, volta a verificar, interrompe a transferência e repete. Recusa a autorização, volta a tentar, concede a permissão de instalação e confirma no Android. Repete a verificação de dados do passo anterior. Não uses o mesmo telefone se já tiver o código superior.
7. Corta apenas a Internet, mantendo o Wi-Fi local. Confirma descoberta, restauro, teclado, movimento e renovação do comando. A falha automática deve ser silenciosa. A consulta manual deve explicar a falha. Repõe Internet e confirma que a mesma versão deixa de ser proposta.

A versão 2 requer instalação manual da versão 3. Só a partir da versão 3 há consultas automáticas, no arranque e com intervalo mínimo de 24 horas. O aviso adiado pode voltar a ser aberto manualmente. Os utilizadores precisam de confirmar a instalação no Android.
