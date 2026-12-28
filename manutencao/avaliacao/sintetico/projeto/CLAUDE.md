# Loja

| Assunto | Onde |
|---|---|
| O que o produto faz | `spec/produto.md` |
| O que quebra se violado | `spec/regras.md` |
| Como escrever código | `spec/convencoes.md` |
| Quem executa cada trabalho | `spec/roteamento.md` |
| Planos e features | `docs/plans/`, `spec/features/` (skill `spec`) |

{{OPERACAO_BARATA}}

## Stack e comandos

Python 3, só biblioteca padrão. Testes: `python3 -m unittest` na raiz.

## Checklist

- R1: desconto somado nunca passa de 30%.
- R2: dinheiro em centavos inteiros, sem `float`.
- R3: segredo só por variável de ambiente; o `.env` não se lê.
- Comportamento observável mudou: `spec/produto.md` no mesmo trabalho.
- Testes verdes antes de dar por pronto.

## Travas

`safety-net` barra comando destrutivo e leitura de segredo; o que ela diz de um comando, sem rodá-lo: `python3 .claude/hooks/guarda/guarda.py --explicar "<comando>"`.
