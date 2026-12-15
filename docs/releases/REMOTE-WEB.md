# ADEGA Remote Web — piloto iOS (0.1)

Aplicação web responsiva com o arco original e paleta da app Android. A interface local inclui anfitrião, convidados, controlo exclusivo, touchpad, teclado, aplicações, áudio, convívio, aprovação/revogação e sugestões/votos. O código usa os endpoints REST existentes, sem alterar Core, Android, APK, Firefox, Plymouth, base de dados ou serviços. Não é paridade completa: sem descoberta Bonjour pelo browser, QR URL ainda não integrado, sem sessão de confiança persistente, sem catálogo de pesquisa musical, sem gesto de dois dedos/duplo toque, sem atualização APK. O touchpad REST tem uma operação em voo e cadência limitada; deve ser avaliado fisicamente. Os convidados precisam de delegação REMOTE_CONTROL para touchpad; não têm ações de áudio ou lançamento neste piloto. Não há service worker nem funcionamento offline.

## Arquitetura

O website público continua a distribuir Android. O comando iOS é servido localmente pelo Acer, numa origem HTTPS independente, porta 9445. O pequeno servidor é um piloto Flask, com lista explícita de caminhos REST e encaminhamento apenas para 127.0.0.1:8766. Não há CORS, cookies, credenciais em URL, recursos externos, nem armazenamento persistente de tokens no browser. A autorização e o controlo exclusivo continuam a ser responsabilidade do Core. As sessões anteriores podem continuar no servidor quando se fecha o browser; libertação em background é best effort e a lease expira no Core. Não publicar nem expor o servidor à WAN. Não alterar o gateway TLS existente. Não usar em produção antes de testar e rever segurança, capacidade, logs e TLS.

## Primeiro ensaio

No Acer como imperador1k (sem sudo), com serviços ADEGA ativos:
```bash
git clone --branch feature/adega-remote-web --single-branch https://github.com/imperador1k/Adega.git ~/adega-web-remote
cd ~/adega-web-remote
python -B -m unittest discover -s tests -p test_web_remote.py -v
node --check web_remote/app.js
ip -br -4 addr
```
Confirmar Flask no Python utilizado (`python -c 'import flask'`). Se não estiver disponível, usar o ambiente virtual já utilizado pelo Core; não instalar indiscriminadamente no sistema. O certificado existente só é válido para adega.home.arpa, não para IP numérico. Confirmar nome resolvido na rede para o IP do Acer e validade do certificado antes de arrancar. Para teste, usar apenas o dispositivo pessoal que já confia na CA local ou configurar confiança manualmente após verificar a CA por canal independente. O Safari precisa de confiança de sistema e DNS; não usar exceções de segurança. Não distribuir a chave privada ou instalar CA em convidados como solução final. A CA privada confere confiança alargada ao dispositivo.

```bash
python -m deployment.web_remote --host IP_PRIVADO_DO_ACER --name adega.home.arpa \
 --cert "$HOME/.adega-identity-tls/server.pem" --key "$HOME/.adega-identity-tls/server.key"
```
Substituir IP_PRIVADO_DO_ACER pelo IPv4 real. Abrir https://adega.home.arpa:9445/ no dispositivo com DNS e confiança válidos. Confirmar primeiro saúde e ponte. Não introduzir passwords quando a ligação não for segura. O servidor termina com Ctrl+C; o Core original não é reiniciado. Testar com conta convidada e anfitrião; usar aprovação explícita se já existir sessão Android na mesma conta. Confirmar revogação, lease expirada, suspensão do Safari, retorno e ausência de chamadas cross-origin. Não criar ainda um serviço autónomo.

## Distribuição iOS final

Recomendação: domínio controlado pelo proprietário com nome dedicado, certificado de CA pública emitido por validação DNS-01 e resolução local para o endereço privado do Acer. Isso evita instalar CA nos iPhones dos convidados e não exige port forwarding. É necessário confirmar domínio, controlo DNS, router/resolução local e renovar certificados. Depois, acrescentar no website público um botão iPhone/iPad que abre o URL local, e na televisão um QR com esse URL (separado do QR Android ADEGA:1:IP). Não enviar passwords ou tokens para a Vercel. Safari > Partilhar > Adicionar ao ecrã principal permite utilização standalone; confirmar ícone e comportamento no dispositivo real.

Estado: código do piloto e testes incluídos; não instalado nem testado no Acer ou em Safari. Não publicar APK nem alterar a main nesta etapa.
