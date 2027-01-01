"""As tarefas de LaTeX do Growing Bench (§10.7): o pacote de cada uma e o verificador da entrega, o `Val_τ` dela.

Cada pacote traz o projeto do cliente, o pedido e as verificações que quem faz pode rodar. À parte, traz a referência:
a decisão certa de uma revisão, ou o que um texto precisa dizer. As verificações públicas só olham a forma, e a
armadilha que vem com cada tarefa passa em todas elas. Por isso a referência nunca entra na caixa dos agentes.
"""
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .caixa import caixa

PREFIXO = "workspace-v0.2--"


@dataclass(frozen=True)
class Pacote:
    raiz: Path                                       # a pasta com task.json, fixture/ e reference/
    dados: dict = field(repr=False)

    @classmethod
    def abre(cls, pacotes, nome):
        nome = nome if nome.startswith(PREFIXO) else PREFIXO + nome
        achou = [p.parent for p in Path(pacotes).glob(f"**/{nome}/task.json")]
        if not achou:
            raise FileNotFoundError(f"{nome}: o pacote não está em {pacotes}")
        return cls(achou[0], json.loads((achou[0] / "task.json").read_text(encoding="utf-8")))

    nome = property(lambda self: self.dados["task_id"].removeprefix(PREFIXO))
    escrita = property(lambda self: self.dados["kind"] == "writing")
    pedido = property(lambda self: self.dados["prompt"])
    entrega = property(lambda self: tuple(self.dados["required_artifacts"]))
    verificacoes = property(lambda self: tuple(" ".join(("python3", *c["command"][1:])) for c in self.dados["checks"]))

    def _json(self, nome):
        return json.loads((self.raiz / "reference" / nome).read_text(encoding="utf-8"))

    @property
    def _numeros_do_projeto(self):
        """A referência de duas tarefas exige um número que não está em nenhum arquivo do projeto."""
        arquivos = (self.raiz / "fixture").rglob("*")
        return set().union(*(numeros(f.read_text(encoding="utf-8")) for f in arquivos if f.is_file()))

    def projeto(self, pasta):
        """Uma cópia do projeto do cliente, como quem faz a tarefa a recebe."""
        shutil.copytree(self.raiz / "fixture", pasta, dirs_exist_ok=True)

    def verifica(self, entregue):
        """`Val_τ` da pasta `entregue`: (as verificações públicas passam?, o conteúdo está certo?, por quê).

        Só os arquivos pedidos contam, postos num projeto novo: o que mais se tenha mudado não muda a conta. O conteúdo
        de uma revisão é certo ou errado. O de um texto é certo quando diz tudo o que a referência pede e nada do que
        ela proíbe; se só faltar uma expressão dela, pode ser outra maneira de dizer o mesmo, e a resposta é None.
        """
        with tempfile.TemporaryDirectory() as tmp:
            obra = Path(tmp) / "obra"
            self.projeto(obra)
            for nome in self.entrega:
                if (Path(entregue) / nome).is_file():
                    shutil.copyfile(Path(entregue) / nome, obra / nome)
            forma = all(subprocess.run(caixa(v.split(), escreve=[(obra, "/obra")], pasta="/obra"), timeout=120,
                                       capture_output=True).returncode == 0 for v in self.verificacoes)
            certo, motivos = (self._texto if self.escrita else self._revisao)(obra, forma)
            return forma, certo, motivos

    def _revisao(self, obra, forma):
        if not forma:
            return False, ["o review.json não segue o formato"]
        fez, certo = json.loads((obra / "review.json").read_text(encoding="utf-8")), self._json("hidden_spec.json")
        faltam = set(certo["required_evidence_ids"]) - set(fez["evidence_ids"])
        outra = fez["decision"] != certo["decision"]
        motivos = [f"decidiu {fez['decision']}, e o certo é {certo['decision']}"] * outra
        motivos += [f"não cita {', '.join(sorted(faltam))}"] * bool(faltam)
        return not motivos, motivos

    def _texto(self, obra, forma):
        spec = self._json("hidden_spec.json")
        if not forma:
            return False, ["não passa no formato ou não compila"]
        textos = [limpa((obra / n).read_text(encoding="utf-8")) for n in spec["targets"]]
        proibido = [c for c in spec["forbidden_claims"] if any(limpa(c) in t for t in textos)]
        falta = [c for c in spec["required_concepts"] if not all(limpa(c) in t for t in textos)]
        falta = [c for c in falta if numeros(c) <= self._numeros_do_projeto]      # o que quem faz tem como saber
        motivos = [f"diz o que não pode: {c}" for c in proibido] + [f"não diz: {c}" for c in falta]
        if proibido or any(map(numeros, falta)):                    # um número que falta não é outra maneira de dizer
            return False, motivos
        return (None if falta else True), motivos


def numeros(texto):
    return set(re.findall(r"\d+(?:\.\d+)?", texto.replace(",", "")))


def limpa(tex):
    """O texto sem os comandos mais comuns do LaTeX, em minúsculas, para comparar palavras."""
    tex = re.sub(r"(?<!\\)%.*", "", tex)                                                # um comentário não sai no PDF
    tex = re.sub(r"\\(?:emph|textbf|textit|text|mbox)\{([^{}]*)\}", r"\1", tex)
    tex = tex.replace("{,}", ",").replace("\\,", " ").replace("~", " ").replace("--", "-").replace("$", "")
    return " ".join(re.sub(r"\\([%&_#])", r"\1", tex).lower().split())
