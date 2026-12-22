# Rotação de confiança RC10

No Windows, com Adega e Adega-Website em fix/system10-rotation e os três clones irmãos, executar tools/windows/Resume-RC10.ps1 no PowerShell 7.4+. O script verifica o ZIP da PS2, o manifesto original e as duas cópias da chave pública antes de pedir a assinatura. A chave privada cifrada permanece exclusivamente na estação de manutenção. Guardar uma cópia cifrada offline e a frase num gestor de palavras-passe com recuperação independente. Nunca colocar segredos no Git.

Validar o canal local com scripts/feed.py e enviar para revisão com Adega.ps1 publish. Só após aprovação e distribuição HTTPS da sequência 2, verificar Adega.ps1 verify. A versão RC9.1 no Acer continua funcional entretanto, mas rejeita manifestos novos até à troca da chave.

## Acer

Não executar durante uma atualização. Usar SSH com identidade do anfitrião previamente confirmada, conta imperador1k, sem sudo. Copiar apenas tools/rotate10.py. Conferir SHA-256 e usar finais de linha LF. Confirmar que o timer e o serviço de verificação estão inativos. O script usa o bloqueio do agente e não reinicia serviços.

```bash
sha256sum rotate10.py
systemctl --user show adega-update.timer adega-update-check.service -p Id -p ActiveState
python -IB rotate10.py check
python -IB rotate10.py install
python -IB rotate10.py check
```

O digest esperado do script é e400bb2792a28d972530051be2205cdbe512b240a8dd843e6647fac612aabf53. A nova chave deve produzir bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58. A chave pública anterior fica em release-system9.bak no runtime, modo 600. Antes de aceitar a sequência 2, reverter com python -IB rotate10.py rollback. Depois de a aceitar, manter a nova confiança e usar a recuperação da versão anterior no Remote para problemas no software. Nunca reduzir high ou seen. A assinatura antiga não foi comprometida de forma conhecida. Se houver suspeita de roubo, não restaurar a confiança antiga.
