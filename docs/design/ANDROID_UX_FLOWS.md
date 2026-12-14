# Percursos da aplicação

## Entrada

MainActivity mantém FLAG_SECURE, o bloqueio de release e a autorização de rede local no Android 37. A aplicação verifica a ligação guardada e procura o serviço DNS-SD quando necessário. Um anúncio é apenas um candidato. O cliente confirma TLS com o nome do servidor, o protocolo e a ponte. Uma falha de certificado não ativa transporte alternativo. É possível repetir a procura ou indicar um IPv4 privado nas opções avançadas. USB e emulador são opções de diagnóstico, disponíveis apenas no cliente de desenvolvimento.

Welcome apresenta o regresso ao dispositivo de confiança, a entrada temporária ou o acesso do anfitrião. As contas de proprietário e administrador são opções da mesma área reservada. A troca pede novamente a palavra-passe e explica a perda de controlo. Esquecer o dispositivo é uma operação local. Terminar sessão tenta revogar o acesso no servidor. As credenciais guardadas continuam protegidas pelo Android Keystore.

## Sessão e comando

A navegação tem Início, Comando, Social e Perfil. Em ecrãs largos ou baixos, a seleção passa para a lateral. Voltar regressa ao início. O perfil permite alterar a sensibilidade, a resposta tátil, consultar diagnósticos e terminar a sessão.

ControlBar interpreta o estado recebido. A recuperação depende da prioridade de perfil e o servidor continua a decidir. Sem geração válida, o touchpad não envia gestos. Na troca de destino, perda de acesso ou passagem para segundo plano, a fila pendente é cancelada. O teclado utiliza o IME nativo, conserva a composição e envia a diferença de texto e Enter em ordem. Não escrever segredos neste campo. O texto só espelha a edição iniciada no telemóvel.

## Convívio e música

O anfitrião inicia um convívio, decide pedidos e gere seis permissões conforme a capacidade anunciada. O acesso completo ao comando deve ser reservado a pessoas de confiança. A revogação e o fim do convívio pedem confirmação. O convidado indica o nome e aguarda aprovação. Sair da espera interrompe a consulta local, sem cancelar o pedido no servidor. O cliente distingue rejeição, expiração e fim do convívio. A consulta é periódica, a cada 4 s no convidado e 5 s no anfitrião quando o cliente está livre. Não é uma garantia de atualização instantânea.

Com o modo de festa ativo, a pesquisa explícita por título ou artista consulta o Core. O campo ignora respostas de uma pesquisa anterior se o texto mudou. O ecrã mostra as sugestões na ordem recebida, seis de cada vez, e o estado do voto. Se o catálogo falhar, pode usar-se a introdução manual. O backend valida duplicados, votos e permissões.

GuestVisit mantém nome, pedido e sessão do convidado apenas na memória do ViewModel. A recriação da interface pode reutilizar essa visita. Sair limpa a referência e a morte do processo exige nova entrada. A palavra-passe do anfitrião é descartada ao recriar o formulário. O perfil selecionado e a opção de lembrar o dispositivo podem sobreviver à rotação.

Se houver falha de ligação, confirmar a rede, voltar a procurar a ADEGA e só depois rever o endereço nas opções avançadas. Uma falha de identidade exige confirmar a data, o endereço e o certificado. Uma sessão expirada exige recuperação do dispositivo de confiança ou nova entrada. Se a transmissão de um comando falhar, confirmar o estado na televisão antes de repetir.
