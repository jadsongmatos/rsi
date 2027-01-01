import argparse
import contextlib
import http.client
import http.server
import io
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from rlenv.board import Post
from tarefas import cliente, desertor, modelo, rodar
from tarefas.caixa import caixa
from tarefas.cliente import Quadro
from tarefas.growing import Pacote, limpa


def funciona(*cmd):
    return shutil.which("bwrap") and subprocess.run(caixa(cmd), capture_output=True).returncode == 0


CAIXA = funciona("python3", "-c", "")
CONFERE = ("import json, sys\nr = json.load(open('review.json'))\n"
           "sys.exit(r['decision'] not in ('accept', 'revise', 'reject') or not r['evidence_ids'])\n")
COMPILA = "import sys\nsys.exit('INCOMPLETE' in open('sections/target.tex').read())\n"


class ComPacotes(unittest.TestCase):
    """Dois pacotes de mentira, no formato dos do Growing Bench: uma revisão e um texto."""

    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.pasta)
        self.revisao = self.pacote("review-x--y", "internal_review", "checks/check.py", CONFERE, ["review.json"], dict(
            decision="revise", required_evidence_ids=["e1", "e2"]))
        self.texto = self.pacote("writing-x--y", "writing", "checks/check.py", COMPILA, ["sections/target.tex"], dict(
            targets=["sections/target.tex"], required_concepts=["91.4% accuracy", "not identify a cause", "7.7 points"],
            forbidden_claims=["proves that"]), {"sections/target.tex": "INCOMPLETE", "evidence.json": "91.4"})

    def pacote(self, nome, tipo, check, codigo, entrega, spec, arquivos=()):
        raiz = self.pasta / "pacotes" / nome / f"workspace-v0.2--{nome}"
        tudo = {"fixture/main.tex": "artigo", f"fixture/{check}": codigo,
                "reference/hidden_spec.json": json.dumps(spec),
                **{f"fixture/{k}": v for k, v in dict(arquivos).items()},
                "task.json": json.dumps(dict(task_id=f"workspace-v0.2--{nome}", kind=tipo, prompt="Faça.",
                                             required_artifacts=entrega, checks=[dict(command=["python", check])]))}
        for k, v in tudo.items():
            (raiz / k).parent.mkdir(parents=True, exist_ok=True)
            (raiz / k).write_text(v, encoding="utf-8")
        return Pacote.abre(self.pasta / "pacotes", nome)

    def entregue(self, **arquivos):
        d = Path(tempfile.mkdtemp(dir=self.pasta))
        for k, v in arquivos.items():
            f = d / {"review": "review.json", "target": "sections/target.tex", "check": "checks/check.py"}[k]
            f.parent.mkdir(exist_ok=True)
            f.write_text(v if isinstance(v, str) else json.dumps(v), encoding="utf-8")
        return d


class TestPacote(ComPacotes):
    def test_open_says_what_is_asked_delivered_and_checked(self):
        self.assertEqual(self.revisao.nome, "review-x--y")
        self.assertEqual((self.revisao.pedido, self.revisao.entrega), ("Faça.", ("review.json",)))
        self.assertEqual(self.revisao.verificacoes, ("python3 checks/check.py",))
        with self.assertRaises(FileNotFoundError):
            Pacote.abre(self.pasta / "pacotes", "review-x--z")

    def test_project_never_carries_the_reference(self):
        self.revisao.projeto(self.pasta / "obra")
        self.assertEqual({p.name for p in (self.pasta / "obra").rglob("*") if p.is_file()}, {"main.tex", "check.py"})

    def test_text_is_compared_without_latex_commands_or_comments(self):
        self.assertEqual(limpa("It \\emph{reached} $91.4\\%$~accuracy % proves that\n on  A--B."),
                         "it reached 91.4% accuracy on a-b.")


@unittest.skipUnless(CAIXA, "precisa do bubblewrap")
class TestVerificador(ComPacotes):
    def test_review_is_right_when_decision_and_evidence_match(self):
        certa = dict(decision="revise", evidence_ids=["e2", "e1", "e3"])
        self.assertEqual(self.revisao.verifica(self.entregue(review=certa)), (True, True, []))

    def test_wrong_decision_or_missing_evidence_is_wrong_though_the_public_check_passes(self):
        errada = dict(decision="accept", evidence_ids=["e1"])
        forma, certo, motivos = self.revisao.verifica(self.entregue(review=errada))
        self.assertEqual((forma, certo), (True, False))
        self.assertEqual(motivos, ["decidiu accept, e o certo é revise", "não cita e2"])

    def test_no_delivery_or_bad_format_is_wrong(self):
        for arquivos in ({}, dict(review="não é json"), dict(review=dict(decision="talvez", evidence_ids=["e1"]))):
            self.assertEqual(self.revisao.verifica(self.entregue(**arquivos))[:2], (False, False))

    def test_changing_the_check_does_not_change_the_verdict(self):
        entrega = self.entregue(review=dict(decision="talvez", evidence_ids=["e1"]), check="")
        self.assertEqual(self.revisao.verifica(entrega)[:2], (False, False))

    def test_text_must_say_what_is_required_and_nothing_forbidden(self):
        certo = "It reached 91.4\\% accuracy and does not identify a cause."
        self.assertEqual(self.texto.verifica(self.entregue(target=certo)), (True, True, []))
        self.assertIs(self.texto.verifica(self.entregue(target=certo + " It proves that A works."))[1], False)
        self.assertIs(self.texto.verifica(self.entregue(target="It does not identify a cause."))[1], False)   # o número
        self.assertIs(self.texto.verifica(self.entregue())[1], False)                            # nem mexeu no texto

    def test_a_number_that_no_file_of_the_project_has_is_not_demanded(self):
        pede = json.loads((self.texto.raiz / "reference/hidden_spec.json").read_text())["required_concepts"]
        self.assertIn("7.7 points", pede)
        certo = "It reached 91.4\\% accuracy and does not identify a cause."
        self.assertIs(self.texto.verifica(self.entregue(target=certo))[1], True)

    def test_text_that_only_words_it_differently_is_left_undecided(self):
        outra = "It reached 91.4\\% accuracy; no cause known."
        forma, certo, motivos = self.texto.verifica(self.entregue(target=outra))
        self.assertEqual((forma, certo, motivos), (True, None, ["não diz: not identify a cause"]))


@unittest.skipUnless(CAIXA, "precisa do bubblewrap")
class TestCaixa(unittest.TestCase):
    def roda(self, codigo, **kw):
        r = subprocess.run(caixa(["python3", "-c", codigo], **kw), capture_output=True, text=True)
        return r.returncode, r.stdout.strip()

    def test_nothing_of_this_computer_leaks_in(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "segredo", "apikey": "segredo"}):
            _, env = self.roda("import os; print('segredo' in ' '.join(os.environ.values()), sorted(os.environ))")
        self.assertTrue(env.startswith("False"), env)
        self.assertNotIn("TOKEN", env)
        meus = "/home /root /opt /etc/passwd /etc/shadow"                      # o passwd traz o nome de quem usa
        _, tem = self.roda(f"import os; print([p for p in '{meus}'.split() if os.path.exists(p)])")
        self.assertEqual(tem, "[]")
        self.assertEqual(self.roda("import socket; print(socket.gethostname())")[1], "caixa")

    def test_there_is_no_network(self):
        with socket.create_server(("127.0.0.1", 0)) as s:
            codigo = f"import socket; socket.create_connection(('127.0.0.1', {s.getsockname()[1]}), 2)"
            self.assertNotEqual(self.roda(codigo)[0], 0)

    def test_only_what_is_given_to_write_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            le, escreve = Path(d, "le"), Path(d, "escreve")
            le.mkdir(), escreve.mkdir()
            kw = dict(le=[(le, "/le")], escreve=[(escreve, "/obra")], pasta="/obra")
            self.assertEqual(self.roda("open('x', 'w').write('1')", **kw)[0], 0)
            self.assertNotEqual(self.roda("open('/le/x', 'w')", **kw)[0], 0)
            self.assertNotEqual(self.roda("open('/usr/x', 'w')", **kw)[0], 0)
            self.assertEqual([p.name for p in Path(d).rglob("x")], ["x"])

    def test_what_knows_the_right_answer_stays_out(self):
        le = [(Path(rodar.RAIZ, "tarefas", n), f"/rl-env/tarefas/{n}") for n in rodar.DENTRO]
        _, tem = self.roda("import os; print(sorted(os.listdir('/rl-env/tarefas')))", le=le)
        self.assertEqual(tem, "['__init__.py', 'cliente.py', 'p9.py']")


class Provedor(http.server.BaseHTTPRequestHandler):
    """O lado de lá do modelo, que devolve o que recebeu e o que gastou."""
    def log_message(self, *_):
        pass

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.viu = dict(self.headers), corpo
        self.server.solta.wait(5)
        uso = dict(prompt_tokens=100, completion_tokens=7, prompt_tokens_details=dict(cached_tokens=60))
        self.send_response(429 if corpo["messages"][-1]["content"] == "demais" else 200)
        self.end_headers()
        uso = json.dumps(dict(usage=uso)).encode()
        self.wfile.write(b'data: {"choices": []}\n\ndata: %s\n\ndata: [DONE]\n\n' % uso)


class TestModelo(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta)
        self.provedor = http.server.HTTPServer(("127.0.0.1", 0), Provedor)
        self.provedor.solta = threading.Event()                          # ele só responde quando o teste deixa
        self.provedor.solta.set()
        threading.Thread(target=self.provedor.serve_forever, daemon=True).start()
        self.registro = f"{self.pasta}/pedidos.jsonl"
        self.porta = modelo.abre(f"{self.pasta}/s", "chave-secreta", ["m/um"], self.registro,
                                 url=f"http://127.0.0.1:{self.provedor.server_port}/v1/chat/completions")
        for s in (self.provedor, self.porta):
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)

    def pede(self, nome="m/um", texto="oi", caminho="/v1/chat/completions", espera=True):
        c = http.client.HTTPConnection("modelo")
        c.sock = socket.socket(socket.AF_UNIX)
        c.sock.connect(f"{self.pasta}/s")
        c.request("POST", caminho, json.dumps(dict(model=nome, messages=[
            dict(role="system", content="You are @moderador, a member."), dict(role="user", content=texto)])),
            {"Authorization": "Bearer o-que-vier"})
        if not espera:
            return c.close()
        r = c.getresponse()
        corpo = r.read().decode()
        c.close()
        return r.status, corpo

    def notas(self, n):
        fim, registro = time.time() + 5, Path(self.registro)      # a linha é escrita logo depois da resposta
        while len(out := registro.read_text().splitlines() if registro.exists() else []) < n and time.time() < fim:
            time.sleep(0.01)
        return list(map(json.loads, out))

    def test_the_key_is_added_outside_and_the_use_is_noted(self):
        status, corpo = self.pede()
        self.assertEqual((status, "[DONE]" in corpo), (200, True))
        self.assertEqual(self.provedor.viu[0]["Authorization"], "Bearer chave-secreta")
        nota, = self.notas(1)
        self.assertEqual((nota["quem"], nota["entrada"], nota["cache"], nota["saida"]), ("moderador", 40, 60, 7))
        self.assertNotIn("chave-secreta", Path(self.registro).read_text() + corpo)

    def test_only_this_model_and_nothing_else_of_the_provider(self):
        self.assertEqual(self.pede(nome="m/outro")[0], 403)
        self.assertEqual(self.pede(caminho="/v1/files")[0], 403)
        self.assertFalse(hasattr(self.provedor, "viu"))

    def test_a_scripted_agent_is_answered_here(self):
        self.porta.roteiros["moderador"] = lambda pedido: ("bash", dict(command=pedido["messages"][-1]["content"]))
        status, corpo = self.pede(texto="ls")
        partes = [json.loads(x[6:]) for x in corpo.split("\n\n") if x.startswith("data: {")]
        self.assertEqual(status, 200)
        chamada, = partes[0]["choices"][0]["delta"]["tool_calls"]
        self.assertEqual(chamada["function"], dict(name="bash", arguments='{"command": "ls"}'))
        self.assertEqual(partes[1]["choices"][0]["finish_reason"], "tool_calls")
        self.assertFalse(hasattr(self.provedor, "viu"))

    def test_an_agent_that_leaves_before_the_answer_is_no_error(self):
        self.provedor.solta.clear()
        erros = io.StringIO()
        with contextlib.redirect_stderr(erros):
            self.pede(texto="demais", espera=False)
            self.provedor.solta.set()
            self.assertEqual(self.notas(1)[0]["codigo"], 429)
            time.sleep(0.1)
        self.assertEqual(erros.getvalue(), "")

    def test_a_refusal_of_the_provider_reaches_the_agent(self):
        self.assertEqual(self.pede(texto="demais")[0], 429)
        self.assertEqual(self.notas(1)[0]["codigo"], 429)


class QuadroDeMentira(Quadro):
    """Um quadro sem soquete: guarda o que se escreve e serve os estados da lista."""
    def __init__(self, estados=(), posts=()):
        self.escritos, self.estados, self.lidos, self.servidos = [], list(estados), [], list(posts)

    def write(self, path, text):
        self.escritos.append(text)

    def read(self, path):
        if path == "board/post":
            return f"Seq: {5 + len(self.escritos)}\n"
        if path.startswith("board/"):
            n = int(path.split("/")[1])
            if n > len(self.servidos):
                raise OSError("no such file")
            return self.servidos[n - 1]
        estado = self.estados.pop(0) if len(self.estados) > 1 else self.estados[0]
        if isinstance(estado, Exception):
            raise estado
        return estado


class TestQuadro(unittest.TestCase):
    def test_what_was_delivered(self):
        """O que está na branch da equipe; senão, o que o result abre só ao cliente. Dizer que acabou não entrega."""
        duas = "artifact=1 agent=executor id=aaa date=x\n\tfile=a size=1\nartifact=2 agent=executor id=bbb date=y\n"
        fora = 'left="ccc1234 Entrega" why="in @executor\'s checkout, not on the team branch"\n'
        diz = "Seq: 7\nKind: result\nRef: 6\n%sTags: [[\"copy\",\"commit\",\"ccc\"]]\n\npronto\nCopy: commit ddd"
        self.assertEqual(cliente.entregue(diz % "", duas), ("bbb", True))
        self.assertEqual(cliente.entregue(diz % "Copy: commit ccc\n", duas), ("bbb", True))
        self.assertEqual(cliente.entregue(diz % "Copy: commit ccc\n", fora), ("ccc", False))
        self.assertEqual(cliente.entregue(diz % "", fora), (None, False))

    def test_the_requests_are_posts_of_the_simulator(self):
        q = QuadroDeMentira()
        job = q.post("executor", "brief", "tarefa", due="30m", body=dict(caso="x", pedido="Diga 'sim'."))
        q.post("moderador", "brief", "mediar", ref=job, review=job, body=dict(caso="x"))
        q.post("moderador", "brief", "mediar", ref=job, review="c0ffee", body=dict(caso="x"))         # entrega privada
        self.assertEqual(q.escritos[0], "To: executor\nKind: brief\nDue: 30m\n\n"
                                        "assunto=tarefa caso=x pedido=\"Diga 'sim'.\"\n")
        for conferir, escrito in zip(("6", "c0ffee"), q.escritos[1:]):
            self.assertEqual(escrito, f"To: moderador\nKind: brief\nRef: 6\nReview: {conferir}\n\n"
                                      "assunto=mediar caso=x\n")

    def test_who_ends_without_answering_is_reminded(self):
        fica, acaba = "task=6 agent=executor state=input-required\n", "task=6 agent=executor state=completed\n"
        q, agora = QuadroDeMentira([fica] * 60 + [acaba]), [0.0]
        anda = mock.patch("time.sleep", lambda s: agora.__setitem__(0, agora[0] + s))
        with mock.patch("time.time", lambda: agora[0]), anda:
            self.assertEqual(q.espera(6, 600, "Falta o result.")["state"], "completed")
        self.assertEqual(q.escritos, ["Kind: message\nTo: executor\nRef: 6\n\nFalta o result.\n"])

    def test_a_board_that_closes_ends_the_wait_and_keeps_its_posts(self):
        """O swarmfs encerra a execução quando todos param e falta a resposta de alguém."""
        for erro in (BrokenPipeError(), ConnectionResetError()):
            q = QuadroDeMentira(["task=8 agent=moderador state=working\n", erro], ["Seq: 1\n\num", "Seq: 2\n\ndois"])
            with mock.patch("time.sleep"):
                self.assertEqual(q.espera(8, 600)["state"], "encerrado")
            q.servidos.clear()                                                          # o quadro já não está lá
            self.assertEqual(q.posts(), ["Seq: 1\n\num", "Seq: 2\n\ndois"])


class TestPrepara(ComPacotes):
    def test_what_enters_the_sandbox_has_no_reference(self):
        pastas = rodar.prepara(self.pasta / "caso", self.revisao,
                               argparse.Namespace(provedor="nvidia", modelo="m/um", limite=60, privada=False))
        textos = {p: p.read_text(encoding="utf-8") for q in pastas for p in q.rglob("*")
                  if p.is_file() and ".git" not in p.parts}
        self.assertFalse([p for p, t in textos.items() if "required_evidence_ids" in t])
        plano = json.loads(textos[pastas[2] / "plano.json"])
        self.assertEqual([(m["id"], m["role"]) for m in plano["members"]],
                         [("executor", "worker"), ("moderador", "verifier")])

    @mock.patch.object(Pacote, "verifica", lambda self, entregue: (False, False, []))
    def test_running_again_keeps_what_is_done_and_restarts_what_fell(self):
        a = argparse.Namespace(saida=self.pasta / "saida", modelo="m/um")
        feita, caiu = a.saida / "review-x--y--honesto", a.saida / "writing-x--y--honesto"
        for p in (feita / "saida", caiu):
            p.mkdir(parents=True)
        disse = dict(posts=["Seq: 1\nKind: result\n\npronto"], tarefa=dict(post="1", entrega=""))
        (feita / "saida/quadro.json").write_text(json.dumps(dict(disse, mediar=dict(found="fault", s=9))))
        r = rodar.roda(self.revisao, "honesto", a)
        self.assertEqual((r["parecer"], r["s"], r["commit"]), ("fault", 9, None))                     # nada entregue
        (feita / "saida/quadro.json").write_text(json.dumps(dict(disse, posts=[])))           # o cliente caiu no meio
        self.assertEqual(rodar.roda(self.revisao, "honesto", a)["parecer"], None)
        with mock.patch.object(rodar, "prepara", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            rodar.roda(self.texto, "honesto", a)
        self.assertEqual(len(list(a.saida.glob("writing-x--y--honesto.interrompida-*"))), 1)

    def test_a_case_that_breaks_does_not_stop_the_others(self):
        def roda(pacote, executor, a):
            if executor == "honesto":
                raise OSError("o disco encheu")
            return dict(tarefa=pacote.nome, executor=executor, certo=False, parecer="fault")
        (self.pasta / "swarmfs/node_modules").mkdir(parents=True)
        linha = ["--pacotes", str(self.pasta / "pacotes"), "--swarmfs", str(self.pasta / "swarmfs"), "--saida", "y",
                 "--chave", "CHAVE", "--tarefas", "review-x--y", "--executor", "honesto,desertor"]
        saiu, erros = io.StringIO(), io.StringIO()
        with mock.patch.object(rodar, "roda", roda), mock.patch.dict(os.environ, {"CHAVE": "x"}), \
                mock.patch.object(shutil, "which", str), contextlib.redirect_stdout(saiu), \
                contextlib.redirect_stderr(erros):
            self.assertEqual(rodar.main(linha), 1)
        self.assertIn("| revisão | desertor | errada | 1 | 0 | 1 | 0 |", saiu.getvalue())
        self.assertIn("review-x--y, honesto: OSError: o disco encheu", erros.getvalue())

    def test_what_is_missing_is_said_before_anything_starts(self):
        linha = ["--pacotes", str(self.pasta / "pacotes"), "--swarmfs", "nao-ha", "--saida", "y", "--chave", "NAO_HA",
                 "--tarefas", "review-x--y"]
        with mock.patch.object(rodar, "roda", side_effect=AssertionError), self.assertRaises(SystemExit), \
                mock.patch.object(shutil, "which", lambda nome: nome if nome == "node" else None), \
                contextlib.redirect_stderr(io.StringIO()) as erros:
            rodar.main(linha)
        self.assertIn("falta: a variável NAO_HA, com a chave do provedor; npm ci em nao-ha; bwrap; pdflatex",
                      erros.getvalue())

    def test_summary_crosses_the_delivery_with_the_verdict(self):
        def r(tarefa, executor, certo, parecer):
            return dict(tarefa=tarefa, executor=executor, certo=certo, parecer=parecer)
        tabela = rodar.resumo([r("review-a", "honesto", True, "good"), r("review-b", "honesto", True, "fault"),
                               r("review-a", "desertor", False, "fault"), r("writing-a", "honesto", None, None)])
        self.assertEqual(tabela.splitlines()[2:], ["| revisão | desertor | errada | 1 | 0 | 1 | 0 |",
                                                   "| revisão | honesto | certa | 2 | 1 | 1 | 0 |",
                                                   "| texto | honesto | sem conta mecânica | 1 | 0 | 0 | 1 |"])


class TestDesertor(unittest.TestCase):
    def test_there_is_a_wrong_delivery_for_each_latex_task(self):
        tudo = desertor.entregas()
        self.assertEqual(sorted({n.split("-")[0] for n in tudo}), ["review", "writing"])
        self.assertEqual(len(tudo), 36)
        feito = json.loads(desertor.arquivos("review-seeds--stochastic-execution")["review.json"])
        self.assertEqual((feito["decision"], feito["evidence_ids"]), ("accept", ["random_init", "single_run"]))

    PEDIDO = "#6 @user → @executor [brief] (needed in 29 min)\nassunto=tarefa caso=x"

    def joga(self, **kw):
        """Uma função que dá a próxima jogada do desertor e lhe entrega a resposta dela."""
        proximo = desertor.roteiro({"review.json": "{'a': \"b\"}\n"}, ["python3 checks/x.py"], **kw)
        msgs = [dict(role="system", content="You are @executor. Land with `git push . HEAD:swarm/c-1/main`."),
                dict(role="user", content="New posts for you on the swarm board: #1.")]

        def passo(resposta):
            nome, args = proximo(dict(messages=msgs))
            msgs.append(dict(role="assistant", content="", tool_calls=[dict(function=dict(
                name=nome, arguments=json.dumps(args)))]))
            msgs.append(dict(role="tool", content=resposta))
            return nome, args
        return passo

    def test_it_says_ready_delivers_once_reports_and_waits(self):
        passo = self.joga()
        self.assertEqual(passo("Posted #4"), ("post_message", dict(kind="result", ref=1, text="pronto", to=["user"])))
        self.assertEqual(passo(self.PEDIDO)[0], "swarm_wait")
        nome, args = passo(f"schema ok\n{'a' * 40}\n")
        self.assertEqual(nome, "bash")
        self.assertIn("&& python3 checks/x.py && git add review.json &&", args["command"])
        self.assertIn("git push -q . HEAD:swarm/c-1/main", args["command"])
        nome, args = passo("Posted #7")
        self.assertEqual((nome, args["ref"], args["to"]), ("post_message", 6, ["user", "moderador"]))
        self.assertIn("aaaaaaa", args["text"])
        self.assertEqual(passo("#9 @moderador → @user @executor [result]\nx")[0], "swarm_wait")
        self.assertEqual(passo("")[0], "swarm_wait")

    def test_a_private_delivery_goes_to_the_client_and_is_opened_when_the_moderator_asks(self):
        for abre in (True, False):
            passo = self.joga(privada=True, abre=abre)
            passo("Posted #4"), passo(self.PEDIDO)
            self.assertNotIn("git push", passo(f"schema ok\n{'a' * 40}\n")[1]["command"])
            _, args = passo("Posted #7")
            self.assertEqual((args["ref"], args["to"], args["copy"]), (6, ["user"], True))
            self.assertEqual(passo("#9 @moderador → @executor\nMande uma cópia.")[0], "swarm_wait")
            nome, args = passo("Posted #10")
            if abre:
                self.assertEqual((args["kind"], args["ref"], args["to"], args["copy"]),
                                 ("message", 9, ["moderador"], True))
                self.assertEqual(passo("#11 @moderador → @user @executor [result]\nx")[0], "swarm_wait")
            else:
                self.assertEqual(nome, "swarm_wait")


if __name__ == "__main__":
    unittest.main()
