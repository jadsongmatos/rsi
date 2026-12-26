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
treino) e `rodada.json` (com que argumentos, versões e placa). O modelo é baixado do Hugging Face na primeira vez.

Se o reforço cair no meio, repita o mesmo comando: ele continua do último ponto guardado, ao lado da pasta SAIDA. Se já
terminou, repetir não faz nada.
"""
import argparse
import json
import os
import subprocess
import tempfile
import time
import zipfile
from functools import partial
from importlib.metadata import version
from itertools import cycle, islice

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
ADAPTADOR = ("adapter_config.json", "adapter_model.safetensors")
# de onde continuar uma etapa que caiu: dois arquivos fixos, reescritos um de cada vez. Se a queda corta a cópia, sobra
# o outro, e nada se apaga: no Google Drive, o que se apaga vai para a lixeira e continua contando na cota
PONTOS = ("ponto-0.zip", "ponto-1.zip")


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
    ap.add_argument("--guardar", type=float, default=20, metavar="MIN",
                    help="de quantos em quantos minutos o reforço guarda de onde continuar")
    a = ap.parse_args(argv)
    a.cenarios = a.cenarios or (IMITADOS if a.imitar else tuple(CENARIOS))
    return a


def pedido(a):
    """O que identifica uma etapa: o nome da pasta e os argumentos que mudam o treino, como o JSON os devolve."""
    dela = dict(vars(a), saida=os.path.basename(os.path.abspath(a.saida)))
    return json.loads(json.dumps({k: v for k, v in dela.items() if k != "guardar"}))


def pronta(a):
    """Se esta etapa terminou e está inteira na pasta. O `rodada.json` é o último que ela escreve, mas o Google Drive
    envia os arquivos em segundo plano: numa queda logo depois, ele pode ter chegado lá sem os outros."""
    try:
        with open(os.path.join(a.saida, "rodada.json"), encoding="utf-8") as fh:
            antes = json.load(fh)
    except (OSError, ValueError):
        return False
    if outros := sorted(k for k, v in pedido(a).items() if k != "saida" and antes.get(k) != v):
        raise SystemExit(f"{a.saida} foi feita com outros argumentos ({', '.join(outros)}): use uma pasta nova")
    partidas = 0 if a.imitar else a.validar * len(a.cenarios)
    nomes = [*(ADAPTADOR if a.passos or a.imitar else ()), *(["episodios.jsonl"] if partidas else ())]
    arquivos = [os.path.join(a.saida, x) for x in nomes]
    if not all(os.path.exists(x) and os.path.getsize(x) for x in arquivos):
        return False
    if partidas:
        with open(arquivos[-1], encoding="utf-8") as fh:
            return sum(1 for _ in fh) >= partidas
    return True


def _pontos(a):
    return [os.path.join(os.path.dirname(os.path.abspath(a.saida)), n) for n in PONTOS]


def _ler_ponto(arquivo):
    """O que um ponto diz de si, ou None se ele não existe ou se a queda o cortou."""
    try:
        with zipfile.ZipFile(arquivo) as z:
            return dict(json.loads(z.read("ponto.json")), arquivo=arquivo) if z.testzip() is None else None
    except (OSError, zipfile.BadZipFile):
        return None


def retomada(a):
    """O ponto mais novo de onde esta etapa continua, ou None: ela não começou ou não guardou nenhum. As etapas de um
    laço dividem os dois arquivos, e cada ponto diz de qual é."""
    if not os.path.exists(os.path.join(a.saida, "episodios.jsonl")):
        return None
    return max((p for p in map(_ler_ponto, _pontos(a)) if p and p["pedido"] == pedido(a)),
               key=lambda p: p["passo"], default=None)


def guardador(a, ponto, sobre):
    """A função que guarda o que o Trainer gravou numa pasta da máquina, começando pelo arquivo que não está em uso."""
    vez = cycle(sorted(_pontos(a), key=lambda x: bool(ponto) and x == ponto["arquivo"]))

    def guarda(pasta, passo):
        with zipfile.ZipFile(next(vez), "w") as z:
            z.writestr("ponto.json", json.dumps(dict(sobre, pedido=pedido(a), passo=passo)))
            for nome in sorted(os.listdir(pasta)):
                z.write(os.path.join(pasta, nome), nome)
    return guarda


def cortar(registro, quantas):
    """Deixa só as primeiras linhas: os episódios jogados depois do ponto vão ser jogados de novo."""
    with open(registro, encoding="utf-8") as fh:
        ficam = [x for x in islice(fh, quantas) if x.endswith("\n")]
    with open(registro, "w", encoding="utf-8") as fh:
        fh.writelines(ficam)


def placa():
    """A placa de vídeo e o pico de memória dela neste processo, ou None em CPU."""
    import torch
    if not torch.cuda.is_available():
        return None
    return dict(nome=torch.cuda.get_device_name(0), pico_gb=round(torch.cuda.max_memory_reserved() / 2**30, 2),
                total_gb=round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2))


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


def comum(a, taxa, local):
    """O que a imitação e o reforço configuram igual. `local` é a pasta da máquina onde o Trainer escreve."""
    import torch
    return dict(output_dir=local, learning_rate=a.taxa or taxa, seed=1 + a.semente, bf16=True, logging_steps=1,
                use_cpu=not torch.cuda.is_available(), per_device_train_batch_size=1, save_strategy="no",
                report_to="none")


def imitador(a, local):
    """Ajuste supervisionado curto: só as respostas do v0 contam na perda, não o que ele leu."""
    from datasets import Dataset
    from transformers.utils import get_json_schema
    from trl import SFTConfig, SFTTrainer
    jogo = dict(assuntos=tuple(a.assuntos), blocos=a.blocos, turnos=a.turnos, cada=a.cada)
    exemplos = [dict(messages=demonstrar(x["semente"], x["cenario"], **jogo), tools=[get_json_schema(Jogo().responder)])
                for x in linhas(sementes(EXEMPLOS, a.semente, a.imitar), "treino", tuple(a.cenarios))]
    cfg = SFTConfig(num_train_epochs=1, max_length=None, assistant_only_loss=True, **comum(a, 2e-4, local))
    return SFTTrainer(args=cfg, train_dataset=Dataset.from_list(exemplos), **carregar(a))


def _relogio(minutos, guarda):
    """Guarda de tempos em tempos, não de passos em passos: uma queda custa o mesmo numa placa lenta e numa rápida."""
    from transformers import TrainerCallback

    class Relogio(TrainerCallback):
        ultima = time.monotonic()

        def on_step_end(self, args, state, control, **_):
            control.should_save = state.global_step < state.max_steps and \
                time.monotonic() - self.ultima >= 60 * minutos

        def on_save(self, args, state, control, **_):
            guarda(os.path.join(args.output_dir, f"checkpoint-{state.global_step}"), state.global_step)
            self.ultima = time.monotonic()
    return Relogio()


def reforco(a, local, guarda):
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
        use_vllm=a.vllm, save_total_limit=1, **comum(a, 1e-5, local))
    jogo = partial(Jogo, assuntos=tuple(a.assuntos), blocos=a.blocos, turnos=a.turnos, cada=a.cada,
                   registro=os.path.join(a.saida, "episodios.jsonl"),
                   contar=lambda resposta: len(texto(CHAMADA.format(resposta), add_special_tokens=False).input_ids))
    treino = linhas(sementes(a.rodada, a.semente, max(a.passos, 1)), "treino", tuple(a.cenarios))
    primeira = VALIDACAO + 1_000 * a.rodada
    prova = linhas(range(primeira, primeira + a.validar), "validação", tuple(a.cenarios))
    return GRPOTrainer(args=cfg, train_dataset=Dataset.from_list(treino), environment_factory=jogo,
                       eval_dataset=Dataset.from_list(prova) if prova else None,
                       callbacks=[_relogio(a.guardar, guarda)], **modelo)


def main(argv=None):
    a = argumentos(argv)
    if pronta(a):
        return print(f"{a.saida}: já está pronta")
    ponto, registro = retomada(a), os.path.join(a.saida, "episodios.jsonl")
    if os.path.exists(registro) and not ponto:
        raise SystemExit(f"{a.saida} já tem episódios de outra rodada: use uma pasta nova")
    os.makedirs(a.saida, exist_ok=True)
    os.environ.setdefault("TRL_EXPERIMENTAL_SILENCE", "1")
    sobre = dict(inicio=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), retomadas=0)
    if ponto:
        sobre = dict(inicio=ponto["inicio"], retomadas=ponto["retomadas"] + 1)
        cortar(registro, ponto["passo"] * a.grupo)
        print(f"{a.saida}: continua do passo {ponto['passo']} de {a.passos}", flush=True)
    with tempfile.TemporaryDirectory() as local:
        t = imitador(a, local) if a.imitar else reforco(a, local, guardador(a, ponto, sobre))
        if a.passos or a.imitar:
            de_onde = ponto and os.path.join(local, "retomada")
            if ponto:
                with zipfile.ZipFile(ponto["arquivo"]) as z:
                    z.extractall(de_onde)
            t.train(resume_from_checkpoint=de_onde)
            t.model.save_pretrained(a.saida, selected_adapters=["default"])
        if a.validar and not a.imitar:
            t.evaluate()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
    with open(os.path.join(a.saida, "passos.json"), "w", encoding="utf-8") as fh:
        json.dump(t.state.log_history, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(a.saida, "rodada.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(vars(a), revisao=REVISAO if a.modelo == MODELO else None, commit=commit, **sobre,
                       fim=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), placa=placa(),
                       versoes={p: version(p) for p in ("torch", "transformers", "trl", "peft")}), fh, indent=1,
                  ensure_ascii=False)


if __name__ == "__main__":
    main()
