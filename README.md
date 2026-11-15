# Minecraft Py 3D

Clone estilo Minecraft feito em **Python + Ursina**, em um único arquivo `main.py`, com menu de modos, ciclo de dia/noite e zumbis noturnos.

## Demonstração

- Menu inicial com **Sobrevivencia** e **Criativo**.
- Mundo de blocos 14x14 com pequenas elevacoes (grama, terra e pedra).
- Quebrar blocos com o botao esquerdo e colocar com o direito.
- Ciclo continuo de dia/noite alterando o ceu, as luzes e o tom da tela.
- Zumbis surgem a noite, perseguem, atacam e queimam ao amanhecer.
- Morte limpa o mundo e volta ao menu inicial.

## Requisitos

- Python 3.8+
- Ursina (`pip install ursina`)

## Como rodar

```bash
pip install ursina
python main.py
```

No Windows tambem existe o atalho `jogar.bat`, que usa o ambiente `.venv` local quando ele existir.

## Controles

| Acao | Tecla |
| --- | --- |
| Olhar ao redor | Mouse |
| Andar | `W` `A` `S` `D` |
| Pular / subir voando | Espaco |
| Descer voando | Shift esquerdo |
| Quebrar bloco / atacar zumbi | Botao esquerdo |
| Colocar bloco | Botao direito |
| Escolher bloco | `1` `2` `3` `4` |
| Voar (apenas Criativo) | `F` |
| Voltar ao menu | `Esc` |

## Modos

**Sobrevivencia**

- 100 de vida com barra no HUD.
- Dano de queda e dano de zumbi (com recarga entre ataques).
- Inventario simples: blocos quebrados viram itens para construir.
- Zumbis aparecem apenas a noite (maximo de 8, um a cada 4 segundos).
- Ao morrer, o mundo e limpo e o menu volta com a mensagem do dia em que voce morreu.

**Criativo**

- Sem dano e sem barra de vida.
- Voo livre com `F` (sobe com Espaco, desce com Shift).
- Construcao e destruicao instantaneas.

## Estrutura

```
main.py        jogo completo (classes Voxel, Zumbi e Jogo)
jogar.bat      atalho do Windows para abrir o jogo
README.md
```

O jogo nao usa nenhum asset externo: apenas cubos, texturas embutidas do Ursina (`white_cube`) e cores da propria engine.

## Detalhes tecnicos

- `Voxel` e o bloco com collider de caixa, usado pelo raycast de quebrar/colocar.
- `Zumbi` persegue o jogador no plano XZ, acompanha a altura do terreno e ataca por proximidade.
- `Jogo` controla menu, HUD, geracao do mundo, ciclo de dia/noite, dano, morte e limpeza das entidades.
- A iluminacao usa `DirectionalLight`/`AmbientLight` e uma camada de escurecimento na tela, garantindo que a noite fique visivel em qualquer versao do Ursina.
- Ursina 8+ nao exporta `FirstPersonController` no pacote raiz, por isso o import e feito de `ursina.prefabs.first_person_controller`.
