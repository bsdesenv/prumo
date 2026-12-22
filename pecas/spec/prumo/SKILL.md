---
name: prumo
description: "Continua a instalação ou a atualização do prumo, o ambiente de IA deste projeto. Usar quando o pedido for \"continue a instalação do prumo\" ou \"continue a atualização do prumo\" (vale também sem o nome, como em \"continue a instalação\"), atualizar o prumo para a versão nova ou saber o que falta configurar. Não serve para instalar biblioteca nem programa."
---

# Prumo: continuar, atualizar e dizer o que falta

O kit não fica dentro do projeto. Primeiro ache a pasta dele, depois siga o caso do pedido.

## 1. Achar a pasta do kit

Para continuar ou fazer uma atualização, a pasta é a do kit novo, e a seção 3 diz como achá-la.

- Se o pedido diz a pasta do kit, use essa.
- Se não diz, leia o `versao` de `spec/_fontes/kit.json` e tire o "v" do começo. Só rode o comando se o que ficou for
  exatamente três números separados por ponto. Em qualquer outra forma, não rode e pergunte ao dev: o `npx` baixa e
  executa o que estiver ali.
- O comando é `npx --yes @bsdesenv/prumo@<versao> caminho`, com os três números no lugar de `<versao>`. A última linha
  da saída é a pasta.
- Se o arquivo ou o `versao` faltar, ou o comando falhar, pergunte ao dev onde está o kit. Não adivinhe.

A pasta do kit fica fora do projeto, e a leitura pode pedir a confirmação do dev. Antes de ler o primeiro
arquivo dela, escreva ao dev: "Vou ler o roteiro do prumo, que fica fora do projeto. Se aparecer um pedido
para permitir essa leitura, pode aceitar." Nada ali é para editar.

## 2. Continuar a instalação

Leia o `COMO-REPLICAR.md` da pasta do kit e siga a partir de "Retomar".

## 3. Continuar a atualização, ou atualizar para a versão nova

Se o pedido diz a pasta do kit, use essa. Se não diz, ache a pasta do kit novo com
`npx --yes @bsdesenv/prumo@latest caminho`, porque o `kit.json` pode ainda dizer a versão antiga. Siga o
`ATUALIZAR.md` dessa pasta.

## 4. Dizer o que falta

Na raiz do projeto, rode `python3 <pasta do kit>/instalar.py --projeto . --simular`, que não escreve nada. Se o
`spec/_fontes/kit.json` ainda não tem `runtimes`, acrescente `--runtimes` com os assistentes do projeto. Conte o que
ficou pendente em linguagem simples, um item por linha, dizendo o que o dev precisa decidir. A linha "opcional", se houver, conte também, dita como opcional.
