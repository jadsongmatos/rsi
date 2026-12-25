"""Ajuste fino de uma LoRA do Qwen3.5-2B que joga o simulador: primeiro imita o v0, depois treina com o ganho do jogo.

    python3 -m lora.treinar --saida comeco --imitar 24      começo: aprende o formato vendo o v0 jogar
    python3 -m lora.treinar --saida r1 --de comeco          uma rodada de reforço a partir dele
    python3 -m lora.treinar --saida p1 --de r1 --passos 0 --validar 8      só joga as sementes de validação

O reforço segue o caminho que o TRL documenta para treinar agentes em ambientes (GRPOTrainer com
`environment_factory`), com o LoRA em todas as matrizes da parte de texto, posto baixo e taxa de 1e-5, como recomenda a
página "LoRA Without Regret" do TRL. A cada passo, `--grupo` episódios jogam a mesma semente: a média deles é a régua de
cada um. O começo por imitação é o "cold start" do DeepSeek-R1: sem ele o modelo de fábrica quase nunca chama a
ferramenta até o fim, todos os episódios do grupo dão zero, e o reforço não tem com que comparar. Ele ensina só o
formato: nos exemplos o lastro, a taxa e a comissão são sorteados, porque quem decora os números do v0 joga sempre
igual, e aí também não há o que comparar.

Grava em SAIDA o adaptador, `episodios.jsonl` (uma linha por episódio, com a conversa), `passos.json` (a trajetória do
treino) e `rodada.json` (com que argumentos e versões). O modelo é baixado do Hugging Face na primeira vez.
"""
import argparse
import json
import os
import subprocess
import time
from functools import partial
from importlib.metadata import version

from ciclo.avaliar import CENARIOS

from .jogo import DO_MODELO, Jogo, abertura, demonstrar

MODELO, REVISAO = "Qwen/Qwen3.5-2B", "15852e8c16360a2fea060d615a32b45270f8a8fc"
# as projeções da parte de texto: a atenção linear (18 camadas), a atenção comum (6) e a MLP de todas; a visão tem
# outros nomes e fica de fora
ALVOS = ["in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj", "q_proj", "k_proj", "v_proj", "o_proj",
         "gate_proj", "up_proj", "down_proj"]
CHAMADA = ("<tool_call>\n<function=responder>\n<parameter=ref>\n1000\n</parameter>\n<parameter=resposta>\n{}\n"
           "</parameter>\n</function>\n</tool_call><|im_end|>")
VALIDACAO = 10**6                   # as sementes da validação começam aqui: o treino nunca as joga
EXEMPLOS = 99                       # a "rodada" cujas sementes o v0 joga para o modelo imitar
# os cenários que ele imita: provocadores, desertores e especialistas. Nos outros o v0 quase só diz sim: em 24 episódios
# dos seis há 32 julgamentos e 4 vítimas pagas; em 24 destes três, 84 e 20, e aparecem todos os assuntos
IMITADOS = tuple(CENARIOS)[1:3] + tuple(CENARIOS)[5:]


def sementes(rodada, semente, quantas):
    """As sementes que uma rodada de treino joga: outras a cada rodada, e outras para cada semente do sorteio."""
    primeira = 10_000 * rodada + 10**9 * semente
    return range(primeira, primeira + quantas)


def linhas(quais, fase, cenarios=tuple(CENARIOS)):
    """O conjunto de dados: a instrução, e as colunas que o TRL entrega a `Jogo.reset`. O treino passa pelos cenários em
    rodízio; a validação joga todos com cada semente."""
    pares = [(s, cenarios[i % len(cenarios)]) for i, s in enumerate(quais)] if fase == "treino" else \
        [(s, c) for c in cenarios for s in quais]
    return [dict(prompt=abertura(), semente=s, cenario=c, fase=fase) for s, c in pares]


def argumentos(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--saida", required=True, help="a pasta do adaptador novo e dos registros")
    ap.add_argument("--de", help="o adaptador de onde continuar; sem ele, o modelo de fábrica")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--imitar", type=int, default=0, metavar="N",
                    help="em vez do reforço, imita N episódios do v0, com os números sorteados")
    ap.add_argument("--passos", type=int, default=100, help="passos de GRPO; 0 não treina")
    ap.add_argument("--grupo", type=int, default=8, help="episódios por passo, todos com a mesma semente")
    ap.add_argument("--validar", type=int, default=0, metavar="N", help="joga N sementes de validação em cada cenário")
    ap.add_argument("--rodada", type=int, default=0, help="muda as sementes do treino e da validação")
    ap.add_argument("--semente", type=int, default=0, help="a do sorteio do treino: repita com várias")
    ap.add_argument("--blocos", type=int, default=20)
    ap.add_argument("--turnos", type=int, default=48, help="quantas decisões do modelo cabem num episódio")
    ap.add_argument("--cada", type=int, default=10, help="de quantos em quantos blocos ele revê a oferta e o lastro")
    ap.add_argument("--assuntos", nargs="+", default=DO_MODELO, help="o que ele decide; o resto o v0 decide")
    ap.add_argument("--cenarios", nargs="+", choices=tuple(CENARIOS),
                    help="padrão: todos no reforço, e só os que têm mais disputas na imitação")
    ap.add_argument("--tokens", type=int, default=10_240, help="o teto da conversa inteira de um episódio")
    ap.add_argument("--resposta", type=int, default=128, help="o teto de cada resposta; a chamada certa usa uns 40")
    ap.add_argument("--taxa", type=float, help="taxa de aprendizado (padrão: 1e-5 no reforço, 2e-4 na imitação)")
    ap.add_argument("--posto", type=int, default=16, help="o posto (r) do LoRA")
    ap.add_argument("--vllm", action="store_true", help="gera com o vLLM, se estiver instalado")
    a = ap.parse_args(argv)
    a.cenarios = a.cenarios or (IMITADOS if a.imitar else tuple(CENARIOS))
    return a


def carregar(a):
    """O modelo e o LoRA como o TRL os recebe: um LoRA novo ou, para continuar, o adaptador já aberto. Só com o
    tokenizador: o processador completo pediria as bibliotecas de imagem, e aqui tudo é texto."""
    from peft import LoraConfig, PeftModel
    from transformers import AutoTokenizer
    from trl.trainer.utils import create_model_from_path
    revisao = REVISAO if a.modelo == MODELO else None
    texto, base = AutoTokenizer.from_pretrained(a.modelo, revision=revisao), \
        create_model_from_path(a.modelo, dtype="bfloat16", revision=revisao)
    # sem o processador, o TRL lê o tamanho do contexto na configuração geral, e no Qwen3.5 ele só está na de texto
    base.config.max_position_embeddings = base.config.get_text_config().max_position_embeddings
    if a.de:
        return dict(model=PeftModel.from_pretrained(base, a.de, is_trainable=True), processing_class=texto)
    lora = LoraConfig(r=a.posto, lora_alpha=32, target_modules=ALVOS, task_type="CAUSAL_LM")
    return dict(model=base, processing_class=texto, peft_config=lora)


def comum(a, taxa):
    """O que a imitação e o reforço configuram igual."""
    import torch
    return dict(output_dir=a.saida, learning_rate=a.taxa or taxa, seed=1 + a.semente, bf16=True, logging_steps=1,
                use_cpu=not torch.cuda.is_available(), per_device_train_batch_size=1, save_strategy="no",
                report_to="none")


def imitador(a):
    """Ajuste supervisionado curto: só as respostas do v0 contam na perda, não o que ele leu."""
    from datasets import Dataset
    from transformers.utils import get_json_schema
    from trl import SFTConfig, SFTTrainer
    jogo = dict(assuntos=tuple(a.assuntos), blocos=a.blocos, turnos=a.turnos, cada=a.cada)
    exemplos = [dict(messages=demonstrar(x["semente"], x["cenario"], **jogo), tools=[get_json_schema(Jogo().responder)])
                for x in linhas(sementes(EXEMPLOS, a.semente, a.imitar), "treino", tuple(a.cenarios))]
    cfg = SFTConfig(num_train_epochs=1, max_length=None, assistant_only_loss=True, **comum(a, 2e-4))
    return SFTTrainer(args=cfg, train_dataset=Dataset.from_list(exemplos), **carregar(a))


def reforco(a):
    from datasets import Dataset
    from trl import GRPOConfig, GRPOTrainer
    modelo = carregar(a)
    texto = modelo["processing_class"]
    cfg = GRPOConfig(
        # um passo gera o grupo inteiro de uma vez e propaga um episódio por vez: é o que poupa memória
        max_steps=max(a.passos, 1), gradient_accumulation_steps=a.grupo, num_generations=a.grupo,
        per_device_eval_batch_size=a.grupo, num_generations_eval=1,
        max_completion_length=a.tokens, chat_template_kwargs={"enable_thinking": False},
        temperature=1.0, top_p=1.0, top_k=20,                     # o que o cartão do modelo recomenda sem raciocínio
        generation_kwargs={"max_tokens" if a.vllm else "max_new_tokens": a.resposta},
        use_vllm=a.vllm, **comum(a, 1e-5))
    jogo = partial(Jogo, assuntos=tuple(a.assuntos), blocos=a.blocos, turnos=a.turnos, cada=a.cada,
                   registro=os.path.join(a.saida, "episodios.jsonl"),
                   contar=lambda resposta: len(texto(CHAMADA.format(resposta), add_special_tokens=False).input_ids))
    treino = linhas(sementes(a.rodada, a.semente, max(a.passos, 1)), "treino", tuple(a.cenarios))
    primeira = VALIDACAO + 1_000 * a.rodada
    prova = linhas(range(primeira, primeira + a.validar), "validação", tuple(a.cenarios))
    return GRPOTrainer(args=cfg, train_dataset=Dataset.from_list(treino), environment_factory=jogo,
                       eval_dataset=Dataset.from_list(prova) if prova else None, **modelo)


def main(argv=None):
    a = argumentos(argv)
    if os.path.exists(os.path.join(a.saida, "episodios.jsonl")):
        raise SystemExit(f"{a.saida} já tem episódios de outra rodada: use uma pasta nova")
    os.makedirs(a.saida, exist_ok=True)
    os.environ.setdefault("TRL_EXPERIMENTAL_SILENCE", "1")
    inicio, t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), (imitador if a.imitar else reforco)(a)
    if a.passos or a.imitar:
        t.train()
        t.model.save_pretrained(a.saida, selected_adapters=["default"])
    if a.validar and not a.imitar:
        t.evaluate()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
    with open(os.path.join(a.saida, "passos.json"), "w", encoding="utf-8") as fh:
        json.dump(t.state.log_history, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(a.saida, "rodada.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(vars(a), revisao=REVISAO if a.modelo == MODELO else None, commit=commit, inicio=inicio,
                       fim=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       versoes={p: version(p) for p in ("torch", "transformers", "trl", "peft")}), fh, indent=1,
                  ensure_ascii=False)


if __name__ == "__main__":
    main()
