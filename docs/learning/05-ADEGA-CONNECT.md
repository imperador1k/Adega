# Encontrar, reconhecer e autenticar

São três perguntas. Onde está o Acer? É a ADEGA esperada? Quem está a pedir acesso? A leitura do QR ou o anúncio da rede respondem à primeira. `AdegaRepository.verifyKiosk` consulta a saúde sob a identidade TLS esperada. Só depois de validar o endereço existe uma base para iniciar sessão.

```mermaid
sequenceDiagram
 participant App
 participant NSD
 participant Acer
 App->>NSD: procurar serviço
 NSD-->>App: endereço candidato
 App->>Acer: TLS e kiosk/health
 alt identidade e ponte válidas
 App->>App: memorizar endereço validado
 App->>Acer: autenticar ou retomar
 else falha
 App->>App: manter alternativa segura
 end
```

Distingue o QR de associação do QR de sala. O segundo conduz a `/after/#` seguido de seis dígitos. O fragmento é lido pelo JavaScript no navegador. O pedido de adesão leva o PIN no corpo. Nenhum destes passos concede o papel OWNER.

**Exercício** · Segue `discoverServer` e o teste connectOnlyPersistsVerifiedEndpoints. Verifica que a alternativa manual também exige validação.
