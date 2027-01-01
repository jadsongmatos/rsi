# De onde vêm as tarefas do catálogo

`rl-env/rlenv/catalogo.jsonl` tem 446 pedidos reais, de quatro conjuntos públicos de tarefas para agentes. Cada token do simulador é um deles (§10.1 da especificação).

| Fonte | Versão | Licença | Tarefas | O que entrou |
| :-- | :-- | :-- | --: | :-- |
| [Growing Bench: Worth It](https://huggingface.co/datasets/takamatsu-hikaru/Growing-Bench-Worth-It), de takamatsu-hikaru | `94922c0` | MIT | 50 | 36 de LaTeX e 14 de Python: o título |
| [Refresh GUI Dataset](https://huggingface.co/datasets/refreshdotdev/Refresh-GUI-dataset), de refreshdotdev | `c4eb042` | Apache-2.0 | 42 de 45 | Friction, Inkscape, FilmCraft, EffectCraft, Blender e Shotcut: a descrição |
| [GameCraft-Bench](https://github.com/FreedomIntelligence/gamecraft-bench), de FreedomIntelligence | `d64cc5d` | Apache-2.0 | 140 | jogos em Godot, de 15 famílias: o nome e a descrição |
| [DeskCraft](https://github.com/mrwwk/DeskCraft), de mrwwk, copyright 2024 XLANG NLP Lab | `73985ec` | Apache-2.0 | 214 de 538 | Kdenlive, Blender, Audacity, Inkscape, GIMP e LibreOffice Writer: a instrução ou, nas tarefas em conversa, a primeira mensagem do cliente |

**O filtro:** só tarefas feitas com programas livres. Ficaram de fora as 3 do OpenRCT2, que pedem os arquivos proprietários do RollerCoaster Tycoon 2, e, do DeskCraft, as de Chrome, VS Code, planilha, apresentação, sistema e vários programas. O [Paper-Writing-Exam](https://huggingface.co/datasets/Jack-Jieke-Wu/Paper-Writing-Exam) não foi usado: a licença dele é `other`, e os autores escrevem que os dados nunca devem aparecer em corpora de treino.

**O que mudamos:** de cada tarefa foi copiado só o texto do pedido, sem quebras de linha e cortado em 160 caracteres, com o identificador que ela tem na fonte. Nenhum arquivo de entrada foi copiado: antes de executar uma tarefa, cada imagem, vídeo, som e fonte tipográfica precisa de procedência e licença conferidas. `scripts/gerar_catalogo.py` refaz o arquivo a partir das fontes.

**O que já foi conferido:** os arquivos das 36 tarefas de LaTeX do Growing Bench, as que [`../tarefas/`](../tarefas/README.md) executa. São 460 (`.tex`, `.json`, `.py` e `.md`), todos de texto, sem imagem, som nem fonte tipográfica. O pacote de cada tarefa declara que o material foi escrito pelo próprio projeto e pode ser publicado, e nenhum arquivo cita outra licença nem outro autor. Eles se baixam da fonte, não vêm neste repositório. Dois lugares trazem trechos deles: as gravações em [`traces/v2.14/`](../../traces/v2.14/README.md) e as entregas erradas que escrevi a partir dos pedidos, em `rl-env/tarefas/erradas.json`. Os arquivos das outras 410 tarefas não foram conferidos.

O texto da Apache-2.0 está em [`Apache-2.0.txt`](Apache-2.0.txt). O Growing Bench é MIT, "Copyright (c) 2026 Growing Bench contributors" ([no repositório dele](https://github.com/Takamatsu-Hikaru/Growing-Bench-Worth-It/blob/main/LICENSE)):

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
