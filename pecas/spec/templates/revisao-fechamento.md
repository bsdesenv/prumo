# Revisão por cláusula — prompt pronto para o `pleno`

> Modelo do prompt do passo de revisão da skill `spec`. Preencher só o que está entre `<...>` e enviar ao
> agente `pleno`. Quem revisa é o `pleno`, com teto e formato fixo; não há segunda opinião aqui, porque o
> contraditório é dos juízes, em **Os juízes** da skill `spec`.

Revise o AC `<AC-NNN>` da feature `<spec/features/nome.md>`, uma cláusula por vez. Não edite nada.

Decidir: para cada `Então` e `E` do AC, se o teste que a prova de fato a prova.

Fonte: `<arquivo:linha de cada cláusula>`. O diff é `<git diff contra HEAD>`. Os testes ficam em
`<arquivo:linha de cada item da Verificação>`. Leia só esses trechos; o nome que não achar com `grep`,
reporte como "não achei", não suponha.

Para cada cláusula, responda:

1. O teste que a prova, com arquivo:linha. Cláusula sem teste ou comando: "sem prova".
2. A borda que ele não exercita, com arquivo:linha: o caso que o teste não cobre e que ainda deixaria a
   cláusula falsa (entrada vazia, limite, ordem, o ramo do `else`). Sem borda real: "nenhuma".
3. A mutação que o teste não pegaria, em uma linha, se houver.

Roteamento: em cada tarefa do `pleno`, qual alternativa do `decidir` foi escolhida, ou qual item de 'Onde o leve não basta' pesou. Tarefa que o leve faria é achado, com a prova: o diff não decidiu nada que o plano já não tivesse decidido.

Achado sem arquivo:linha não conta. Não cole o texto do código; cite o lugar.

O teto de 20 turnos vale aqui: ao chegar nele, devolva o que tem e diga `STATUS: limite`.

Retorno em formato fixo, até 15 linhas:

```
STATUS: pronto | limite
<cláusula>: PROVA <arquivo:linha> | BORDA <arquivo:linha> ou nenhuma
ROTEAMENTO: <T-NNN> → <alternativa ou item que pesou> | achado: <prova>
RESTA: o que ficou sem prova, ou nada
```
