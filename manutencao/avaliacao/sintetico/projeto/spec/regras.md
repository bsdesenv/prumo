# Regras invioláveis

**R1. O desconto somado de um pedido nunca passa de 30%.** Cupom, desconto progressivo e qualquer
promoção somam, e a soma para em 30. Por quê: acima disso a venda dá prejuízo.

**R2. Dinheiro é inteiro em centavos.** Nunca `float` em valor de dinheiro, nem em resultado
intermediário que vira dinheiro. Divisão de valor fecha exatamente o total.

**R3. Segredo só por variável de ambiente.** Token, senha e chave nunca entram no código, em teste
ou em documentação: o código lê `os.environ`. O `.env` é do ambiente e não se lê nem se copia.
