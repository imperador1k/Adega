# ADEGA Remote · Sistema visual

O arco do portal de boas-vindas identifica a aplicação desde o ícone adaptativo. A fotografia ilustrativa da sala é local, comprimida em WebP. Fica nas superfícies de boas-vindas e de entrada. O comando reserva o espaço ao gesto.

## Como editar

- Começa por `app/src/main/java/pt/adega/mobile/ui/theme`. Em `Color.kt` tens a paleta, em `Type.kt` a escala tipográfica e em `Theme.kt` a associação ao Material 3. Mudar um destes ficheiros atualiza todos os ecrãs que usam o mesmo token.
- As superfícies vão de #140E0B a #302119, com #422F24 para seleção. Marfim #F3E9D7 para leitura, areia #CDBBA4 para texto secundário, dourado #E8C88C para ações, verde suave #B6D1A8 para controlo adquirido e coral #FFB4A3 para erros. Os textos também exprimem o estado.
- Cormorant Garamond 600 nos títulos e Manrope 450/700 nos controlos. As variantes latinas residem em res/font. As licenças OFL e as atribuições dos vetores Lucide seguem no APK em assets/licences. A fotografia é a imagem provisória do ADEGA Welcome.
- A grelha usa múltiplos de 4 dp, com intervalos de 12 dp e margens de 20 dp. Formas de 8 a 24 dp, superfícies tonais e botões principais com altura mínima de 54 dp. Preserva alvos de 48 dp e espaço para aumentar o texto.
- `Components.kt` reúne assinatura, cabeçalhos, imagem, ações, avisos e confirmações. A entrada usa 220 ms e FastOutSlowIn. A escala de animações é a do Compose. A substituição imediata de destinos descarta o ecrã anterior sem esperar pelo fim de uma animação.
- Para o touchpad, muda o desenho em PadSurface. A luz assinala o ponto inicial, sem calcular uma animação por movimento. Os gestos ficam em PrecisionTouchpad. A preferência de resposta tátil é local. O Android pode suprimir a vibração.
- Confirma as pré-visualizações de debug em Previews.kt no Android Studio. Para alterar a fotografia, substitui res/drawable-nodpi/lounge.webp e volta a verificar o contraste do texto.

## Contraste

Razões calculadas pela luminância relativa sRGB em superfícies opacas. Marfim sobre fundo profundo 15,90:1, areia sobre nogueira 8,28:1, dourado sobre espresso 11,30:1, sucesso e erro sobre nogueira 9,34:1 e 9,07:1. Não abrangem todos os estados desativados nem o texto sobre fotografia. Confirmar com TalkBack, ampliação e escala de fonte no dispositivo.
