<p>
<a href="../README.md"><img src="../img/menu-agora.b6433b86.svg" width="64" alt="Agora"></a>
<a href="planos.md"><img src="../img/menu-planos.3246a32a.svg" width="68" alt="Planos"></a>
<a href="frentes.md"><img src="../img/menu-frentes.ab37f2aa.svg" width="74" alt="Frentes"></a>
<a href="mensagens.md"><img src="../img/menu-mensagens.79a7c029.svg" width="96" alt="Mensagens"></a>
<a href="linha-do-tempo.md"><img src="../img/menu-linha-do-tempo.5ec45d60.svg" width="122" alt="Linha do tempo"></a>
<a href="produto.md"><img src="../img/menu-produto.38326f41.svg" width="77" alt="Produto"></a>
<a href="ambiente.md"><img src="../img/menu-ambiente-atual.8bc34c6b.svg" width="86" alt="Ambiente (tela atual)"></a>
</p>

# Ambiente

## Agentes

| Agente | Para que serve | Degrau | Vezes neste plano |
|---|---|---|---|
| <code>mecanico</code> | Faz a tarefa que já vem desenhada: arquivos, modelo e como conferir. | leve | 4 |
| <code>pleno</code> | Faz a tarefa que ainda tem uma decisão técnica local. | médio | 3 |
| <code>levantamento</code> | Só lê: procura, conta e lista o que há no código. | leve | 5 |
| <code>juiz</code> | Confere o que não escreveu, com prova em cada achado. | forte | 2 |
| <code>etapa</code> | Conduz uma etapa do plano: entrega as tarefas, confere e grava. | médio | 3 |
| <code>condutor</code> | Conduz a fase inteira quando a conversa principal já está longa. | forte | 0 |

## Travas

| Trava | O que barra | Nesta máquina |
|---|---|---|
| Apagar em massa | Comando que apaga pasta inteira ou muitos arquivos de uma vez. | ✓ ligada |
| Reescrever o histórico | Envio forçado ao git, que apagaria o trabalho da outra frente. | ✓ ligada |
| Destruir o banco | Comando que apaga tabela, banco ou todos os registros. | ✓ ligada |
| Ler segredo | Abrir arquivo de senha, chave ou credencial. | ✓ ligada |
| Mexer nas próprias travas | Agente editando o que o segura. | ✓ ligada |
| Conferência antes do commit | Commit sem os testes da parte que mudou. Para ligar, peça ao assistente. | ✕ desligada |

## Consumo

<p>
<img src="../img/consumo.2c532eee.svg" width="716" alt="Consumo por dia em 7 dias, em US$, por degrau de modelo.">
</p>

<details>
<summary>Os mesmos números em tabela</summary>

| Dia | Leve | Médio | Forte |
|---|---|---|---|
| 9 dez | 0,62 | 2,10 | 1,35 |
| 10 dez | 0,48 | 1,20 | 0,00 |
| 11 dez | 0,35 | 0,90 | 0,80 |
| 15 dez | 0,20 | 0,75 | 3,10 |
| 16 dez | 1,05 | 3,40 | 1,20 |
| 17 dez | 0,94 | 2,15 | 0,60 |
| 18 dez | 0,71 | 2,80 | 0,95 |

</details>

## Saúde

| O que se confere | Estado | O que diz |
|---|---|---|
| Versão do kit | ✓ em ordem | 1.9.0, a mais recente. |
| Validador do plano | ✓ em ordem | As 11 tarefas, os 7 critérios e as dependências conferem. |
| Conferência automática no servidor | ! atenção | A última rodada da frente 1 falhou num teste de T-103, que está parada. |
| Spec em dia | ! atenção | Há 2 perguntas do plano sem resposta: Q-1 e Q-2. |

---

<sub>Gerado pelo prumo a partir dos arquivos do projeto, com o que havia até 18 dez, 15:02. Não edite à mão: a próxima geração sobrescreve.</sub>
