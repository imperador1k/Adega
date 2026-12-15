# Hotfix de arranque — 1.0-rc2 (4)

## Evidência do dispositivo

Em 15-12-2026, o APK publicado com código 3, 1.0-rc1, falhou repetidamente ao iniciar MainActivity. O log apresenta:

```text
java.lang.IllegalAccessError: Class kotlin.text.f extended by class ta1 is inaccessible
at okhttp3.internal.Util.<clinit>(Util.kt:604)
at okhttp3.OkHttpClient$Builder.<init>(OkHttpClient.kt:471)
at pt.adega.mobile.data.AdegaRepository.<init>(AdegaRepository.kt:36)
```

O erro ocorre durante a construção do repositório, antes da autenticação ou descoberta. A causa imediata é uma classe inacessível; a hipótese principal é uma incompatibilidade de acesso/reempacotamento na otimização parcial R8 que abrangia Kotlin e não OkHttp. Desativamos temporariamente a otimização release e removemos a configuração parcial, sem alterar o transporte, certificado, permissões, identificador ou assinatura.

## Validação obrigatória

- Compilar clean, testDebugUnitTest, lintRelease e assembleRelease.
- Assinar localmente com a chave de distribuição existente; verificar apksigner e metadados (pt.adega.mobile, código 4, não debuggable).
- Instalar por cima do código 3 com a mesma chave, sem apagar dados; abrir e verificar ausência de crash. Repetir uma instalação limpa num segundo dispositivo.
- Testar descoberta, autenticação, controlo, heartbeat e consulta manual de atualizações.
- Não publicar até confirmar fisicamente o arranque da variante release assinada. Como o código 3 encerra no arranque, a recuperação exige instalação manual do APK 4.
- Suspender a divulgação do APK 3 enquanto se valida a correção. Manter o contador publicado em 3; nunca reutilizar esse código.
- Guardar o mapping da versão 3, se disponível, para retrace e análise posterior. Só reativar R8 após ensaios do APK release real; testes JVM/debug e compilação isolada não são suficientes.

Estado: correção candidata preparada a partir do log de execução; compilação e ensaios físicos ainda pendentes. Não foi alterado o website nem a main.
