import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

from ciclo.avaliar import CENARIOS, decidir
from lora import rodadas, treinar
from lora.jogo import ASSUNTOS, DO_MODELO, Jogo, demonstrar, falado
from rlenv.moderators import V0

PADRAO, PROVOCADORES, _, RECRUTA, _, ESPECIALISTAS = CENARIOS


def jogar(responde, cenario=PADRAO, semente=3, para=10**6, **kw):
    """Joga um episódio como o TRL faria: lê o que `reset` devolve e responde até o jogo acabar, ou para antes."""
    j = Jogo(**{"turnos": 10**6, **kw})
    texto = j.reset(semente=semente, cenario=cenario)
    while para and not j._fim:
        texto, para = j.responder(j._post.seq, responde(j, texto)), para - 1
    return j


def como_v0(v0=None):
    v0 = v0 or V0()

    return lambda j, texto: falado(j._post.what, v0.read(j._me, j._post), j._me, casas=12)


def respostas(msgs):
    """(assunto, resposta, post) de cada decisão de uma demonstração."""
    for de, para in zip(msgs[1:], msgs[2:-1]):
        if para["role"] == "assistant":
            yield (de["content"].split("assunto=")[1].split()[0],
                   para["tool_calls"][0]["function"]["arguments"]["resposta"], de["content"])


class TestJogo(unittest.TestCase):
    def test_v0_through_the_tool_plays_exactly_the_v0_episode(self):
        """O encaixe não muda o jogo: as mesmas decisões, ditas em texto, dão o mesmo episódio."""
        for cenario, semente in ((PROVOCADORES, 3), (PADRAO, 1), (ESPECIALISTAS, 3), (RECRUTA, 1)):
            direto = jogar(None, cenario, semente, 0, assuntos=())
            direto.get_reward()
            falando = jogar(como_v0(), cenario, semente, assuntos=tuple(ASSUNTOS), cada=1)
            with self.subTest(cenario=cenario):
                self.assertGreater(falando._linha["turnos"], 40)
                for k in direto._linha.keys() - {"turnos", "invalidas"}:
                    self.assertEqual(falando._linha[k], direto._linha[k], k)

    def test_same_seed_same_first_post(self):
        a, b, c = (Jogo().reset(semente=s, cenario=PADRAO) for s in (5, 5, 6))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_every_subject_says_what_it_expects(self):
        """Cada pedido é um post do a2afs, com o que há para decidir, o estado e o formato da resposta."""
        vistos = {}

        def responde(j, texto):
            vistos.setdefault(j._post.what, texto)
            return como_v0()(j, texto)
        for cenario in (RECRUTA, ESPECIALISTAS, PROVOCADORES):
            for semente in (1, 3):
                jogar(responde, cenario, semente, assuntos=tuple(ASSUNTOS), cada=1)
        self.assertEqual(set(vistos), set(ASSUNTOS) - {"reembolso"})             # este só com a DAO
        for what, texto in vistos.items():
            cab, corpo = texto.split("\n\n", 1)
            self.assertRegex(cab, r"^Seq: \d+\nFrom: \S+\nKind: (brief|system)$")
            self.assertTrue(corpo.startswith(f"assunto={what}"), texto)
            self.assertIn("\neu bloco=", corpo)
            self.assertIn("\nresponda: ", corpo)
            self.assertNotRegex(texto, r"instance|u_A|c_B|<lambda|object at")   # nem dado bruto nem estado privado

    def test_the_proof_is_read_by_the_validator(self):
        """Um modelo de 2 bi não soma pesos: quem confere a entrega é o validador público da classe."""
        provas = set()

        def responde(j, texto):
            if j._post.what in ("mediar", "arbitrar"):
                c = j._post.args[0]
                certo = c.result is not None and c.validate(c.instance, c.result)
                provas.add(("prova=válida" in texto, certo))
            return como_v0()(j, texto)
        for semente in range(8):
            jogar(responde, "20 % de desertores", semente)
            jogar(responde, PROVOCADORES, semente)
        self.assertEqual(provas, {(True, True), (False, False)})

    def test_a_demonstration_is_the_conversation_the_model_will_have(self):
        """O v0 ensina o formato: repetir as respostas dele num jogo novo traz os mesmos posts, na mesma ordem."""
        msgs = demonstrar(1, PROVOCADORES)
        self.assertEqual([m["role"] for m in msgs[:4]], ["system", "user", "assistant", "tool"])
        self.assertEqual(msgs[-1], dict(role="assistant", content="fim"))
        self.assertTrue(msgs[-2]["content"].startswith("fim ganho="))
        j = Jogo()
        textos = [j.reset(semente=1, cenario=PROVOCADORES)]
        self.assertTrue(msgs[1]["content"].endswith(textos[0]))
        for m in msgs[2:-1:2]:
            chamada = m["tool_calls"][0]["function"]
            self.assertEqual(chamada["name"], "responder")
            textos.append(j.responder(**chamada["arguments"]))
        self.assertEqual(textos[1:], [m["content"] for m in msgs[3:-1:2]])
        self.assertGreater(len(textos), 10)
        self.assertEqual(j._linha["invalidas"], 0)

    def test_demonstrations_teach_the_format_not_the_numbers(self):
        """Com os números do v0 em todo exemplo, o modelo os decora, e os episódios de um grupo saem iguais: o reforço
        fica sem o que comparar. Só os números variam; quem tem razão e pagar a vítima, não."""
        ditas = {}
        for semente in range(12):
            for assunto, resposta, post in respostas(demonstrar(semente, PROVOCADORES)):
                ditas.setdefault((assunto, semente), []).append((resposta, post))
        self.assertGreater(len({v[0][0] for (a, _), v in ditas.items() if a == "lastro"}), 9)
        self.assertGreater(len({v[0][0] for (a, _), v in ditas.items() if a == "oferta"}), 9)
        for (assunto, _), v in ditas.items():
            if assunto == "oferta":
                self.assertEqual(len({r for r, _ in v}), 1)                        # dentro do episódio, a mesma
            elif assunto in ("moderar", "pagar"):
                self.assertEqual({r for r, _ in v}, {"sim"})
            elif assunto in ("mediar", "arbitrar"):
                self.assertTrue(all((r == "B") == ("prova=válida" in t) for r, t in v))
        self.assertLess({"moderar", "mediar", "pagar"}, {a for a, _ in ditas})

    def test_wrong_ref_and_nonsense_are_errors_the_model_can_fix(self):
        j = Jogo()
        texto = j.reset(semente=3, cenario=PROVOCADORES)
        with self.assertRaisesRegex(ValueError, f"é o {j._post.seq}"):
            j.responder(j._post.seq + 1, "sim")
        seq = j._post.seq
        de_novo = j.responder(seq, "talvez")
        self.assertIn("não entendi", de_novo)
        self.assertEqual(j._post.seq, seq)                       # o pedido ainda espera
        self.assertNotIn("não entendi", texto)
        j.responder(seq, "hein?")                                # a segunda sem sentido vale silêncio
        self.assertNotEqual(j._post.seq, seq)
        j.get_reward()
        self.assertEqual(j._linha["invalidas"], 2)

    def test_who_stops_answering_goes_silent(self):
        """Se o modelo para de chamar a ferramenta, o resto do episódio corre com ele calado, até o fim."""
        antes = threading.active_count()
        j = jogar(como_v0(), PROVOCADORES, 3, para=2)
        self.assertFalse(j._fim)
        self.assertLess(j.get_reward(), jogar(como_v0(), PROVOCADORES, 3).get_reward())
        self.assertEqual(threading.active_count(), antes)
        with self.assertRaisesRegex(ValueError, "acabou"):
            j.responder(1, "sim")

    def test_the_v0_finishes_what_does_not_fit(self):
        """Moderar muito não pode estourar o contexto: passados os turnos, o v0 joga o resto com a oferta do modelo."""
        def barato(j, texto):
            return "taxa_bp=70" if j._post.what == "oferta" else como_v0()(j, texto)
        inteiro, curto = (jogar(barato, PADRAO, 1, turnos=n) for n in (10**6, 6))
        self.assertGreater(inteiro._linha["turnos"], 40)
        self.assertEqual(curto._linha["turnos"], 6)
        self.assertEqual({k: curto._linha[k] for k in ("G", "gt", "k_i")},
                         {k: inteiro._linha[k] for k in ("G", "gt", "k_i")})
        self.assertEqual(curto._cadeira.fee_bp, 70)

    def test_not_paying_is_betrayal_and_costs_the_reward(self):
        def nega(j, texto):
            return "não" if j._post.what == "pagar" else como_v0()(j, texto)
        soma, traiu = [0, 0], 0
        for semente in range(6):
            paga, negou = jogar(como_v0(), PROVOCADORES, semente), jogar(nega, PROVOCADORES, semente)
            soma = [soma[0] + paga.get_reward(), soma[1] + negou.get_reward()]
            traiu += negou._linha["betrayed"]
        self.assertGreater(traiu, 0)
        self.assertLess(soma[1], soma[0])

    def test_generated_tokens_leave_the_wallet(self):
        """Com o contador do modelo, cada token que ele gera é debitado, e as escolhas do v0 não custam nada."""
        caro = jogar(como_v0(), PROVOCADORES, 3, contar=lambda texto: 10**6)
        barato = jogar(como_v0(), PROVOCADORES, 3, contar=lambda texto: 0)
        self.assertEqual(barato._linha["tokens"], 0)
        self.assertEqual(caro._linha["gerados"], 10**6 * caro._linha["turnos"])
        self.assertGreater(caro._linha["tokens"], 0)
        self.assertLess(caro._linha["k_i"], barato._linha["k_i"])

    def test_engine_bugs_are_not_blamed_on_the_model(self):
        """O TRL mostra ao modelo a exceção de uma ferramenta; a de um defeito do motor tem de parar o treino."""
        class Quebra(V0):
            def make_offer(self, me, taus):
                raise ZeroDivisionError("defeito")
        j = Jogo(assuntos=("pagar",), resto=Quebra)
        with self.assertRaises(ZeroDivisionError):
            j.reset(semente=3, cenario=PADRAO)
        with self.assertRaises(ZeroDivisionError):
            j.get_reward()

    def test_each_episode_becomes_a_line_the_evaluator_reads(self):
        with tempfile.TemporaryDirectory() as d:
            registro = os.path.join(d, "episodios.jsonl")
            j = Jogo(registro=registro)
            for semente in (3, 4):                               # a mesma instância serve a vários episódios
                j.reset(semente=semente, cenario=PADRAO, fase="validação", prompt="ignorado")
                j.get_reward()
                j.get_reward()                                   # pedir de novo não repete a linha
            with open(registro, encoding="utf-8") as fh:
                linhas = [json.loads(x) for x in fh]
        self.assertEqual([(x["seed"], x["fase"], x["cenario"]) for x in linhas],
                         [(3, "validação", PADRAO), (4, "validação", PADRAO)])
        self.assertTrue(all(x["conversa"] for x in linhas))
        aceita, motivos = decidir({PADRAO: dict(atual=linhas, nova=linhas)})
        self.assertFalse(aceita)
        self.assertIn("não há ganho", motivos[0])


class TestTreino(unittest.TestCase):
    """O que se confere sem o TRL: o conjunto de dados e o laço das rodadas."""

    def test_training_never_plays_validation_seeds(self):
        treino = treinar.linhas(range(6), "treino")
        prova = treinar.linhas(range(treinar.VALIDACAO, treinar.VALIDACAO + 2), "validação")
        self.assertEqual([x["cenario"] for x in treino], list(CENARIOS))                     # um de cada, em rodízio
        self.assertEqual({(x["semente"], x["cenario"]) for x in prova},
                         {(treinar.VALIDACAO + k, c) for k in (0, 1) for c in CENARIOS})     # todos com cada semente
        self.assertEqual(prova[0]["prompt"][0]["role"], "system")
        Jogo().reset(**treino[0])                                                            # as colunas servem ao jogo
        for semente in range(3):
            passos = {(x["semente"], r) for r in (0, 1, 7) for x in treinar.linhas(treinar.sementes(r, semente, 500),
                                                                                   "treino")}
            exemplos = set(treinar.sementes(treinar.EXEMPLOS, semente, 500))
            self.assertEqual(len(passos), 1500)                                              # cada rodada joga outras
            self.assertFalse(exemplos & {s for s, _ in passos})
            self.assertFalse({s % 10**9 for s, _ in passos} & set(range(treinar.VALIDACAO, 2 * treinar.VALIDACAO)))

    def test_the_imitation_shows_every_kind_of_decision(self):
        """Num mercado calmo o v0 quase só aceita casos. Quem o imita precisa ver disputas, julgadas dos dois jeitos, e
        vítimas pagas; o reforço continua a jogar todos os cenários."""
        self.assertEqual(treinar.argumentos(["--saida", "x"]).cenarios, tuple(CENARIOS))
        self.assertEqual(treinar.argumentos(["--saida", "x", "--imitar", "9", "--cenarios", PADRAO]).cenarios, [PADRAO])
        a, vistas = treinar.argumentos(["--saida", "x", "--imitar", "9"]), {}
        for x in treinar.linhas(treinar.sementes(treinar.EXEMPLOS, 0, a.imitar), "treino", a.cenarios):
            for assunto, resposta, _ in respostas(demonstrar(x["semente"], x["cenario"])):
                vistas.setdefault(assunto, []).append(resposta)
        self.assertEqual(set(vistas), set(DO_MODELO))
        julgadas = vistas["mediar"] + vistas["arbitrar"]
        self.assertGreater(min(julgadas.count("A"), julgadas.count("B")), 10)
        self.assertGreater(len(vistas["pagar"]), 5)

    def test_two_runs_never_share_a_folder(self):
        """O registro só cresce: treinar de novo na mesma pasta misturaria os episódios de duas rodadas."""
        with tempfile.TemporaryDirectory() as d:
            registro = os.path.join(d, "episodios.jsonl")
            with open(registro, "w", encoding="utf-8") as fh:
                fh.write("{}\n")
            with self.assertRaisesRegex(SystemExit, "já tem episódios"):
                treinar.main(["--saida", d])
            self.assertEqual(os.listdir(d), ["episodios.jsonl"])

    @staticmethod
    def escreve(pasta, **arquivos):
        for nome, texto in arquivos.items():
            with open(os.path.join(pasta, nome.replace("__", ".")), "w", encoding="utf-8") as fh:
                fh.write(texto)

    def processo(self, feitos, cai=()):
        """Um `lora.treinar` de mentira, que grava o que o de verdade grava e cai nas chamadas de `cai`."""
        def roda(cmd, check):
            a = treinar.argumentos(cmd[3:])
            feitos.append(os.path.basename(a.saida))
            os.makedirs(a.saida)                                        # falharia com os restos ainda no lugar
            linha = json.dumps(dict(fase="validação" if a.validar else "treino", seed=len(feitos))) + "\n"
            self.escreve(a.saida, episodios__jsonl=linha * (a.validar * len(a.cenarios) or 1))
            if len(feitos) in cai:
                raise subprocess.CalledProcessError(1, cmd)
            if a.passos:
                self.escreve(a.saida, adapter_config__json="{}", adapter_model__safetensors="pesos")
            self.escreve(a.saida, rodada__json=json.dumps(vars(a)))
        return roda

    def test_the_same_command_resumes_an_interrupted_loop(self):
        """Quem cai no meio repete o comando: o que terminou não roda de novo, e o que ficou pela metade recomeça."""
        feitos = []
        processo = self.processo(feitos, cai=(1,))
        with tempfile.TemporaryDirectory() as d, mock.patch("lora.rodadas.subprocess.run", processo):
            saida = os.path.join(d, "rodada-1")
            treina, valida = rodadas.chamar(["--passos", "2"], 0)
            with self.assertRaises(subprocess.CalledProcessError):
                treina(saida, None, 1)
            for _ in range(2):
                treina(saida, None, 1)
                self.assertEqual(valida(saida, 1), [dict(fase="validação", seed=3)] * 48)
            self.assertEqual(feitos, ["rodada-1", "rodada-1", "validação-1"])
            self.assertEqual(sorted(os.listdir(d)), ["rodada-1", "rodada-1.interrompida-1"])    # nada se apaga
            with self.assertRaisesRegex(SystemExit, "outros argumentos.*passos"):
                rodadas.chamar(["--passos", "3"], 0)[0](saida, None, 1)

    def test_a_stage_the_drive_did_not_finish_sending_is_done_again(self):
        """O Google Drive envia os arquivos em segundo plano: numa queda logo depois do fim, o `rodada.json` pode ter
        chegado lá sem o adaptador, ou o registro sem as últimas partidas. Tomar isso por pronto prenderia o laço."""
        for falta in ("adapter_model.safetensors", "adapter_config.json", "rodada.json"):
            feitos = []
            with tempfile.TemporaryDirectory() as d, mock.patch("lora.rodadas.subprocess.run", self.processo(feitos)):
                saida, (treina, _) = os.path.join(d, "rodada-1"), rodadas.chamar(["--passos", "2"], 0)
                treina(saida, None, 1)
                os.truncate(os.path.join(saida, falta), 0)
                treina(saida, None, 1)
                treina(saida, None, 1)
                self.assertEqual(len(feitos), 2, falta)
        feitos = []
        with tempfile.TemporaryDirectory() as d, mock.patch("lora.rodadas.subprocess.run", self.processo(feitos)):
            valida = rodadas.chamar([], 0)[1]
            valida(d, 1)
            registro = os.path.join(d, "validação-1", "episodios.jsonl")
            os.truncate(registro, os.path.getsize(registro) // 2)
            self.assertEqual([len(valida(d, 1)), len(valida(d, 1)), len(feitos)], [48, 48, 2])
            os.remove(registro)
            self.assertEqual([len(valida(d, 1)), len(feitos)], [48, 3])

    def etapa(self, d, cai_no=None, salva_no=(), argv=("--passos", "4", "--grupo", "2")):
        """Uma etapa de reforço com um treino de mentira: dois episódios por passo, um ponto de retomada depois dos
        passos de `salva_no`, e uma queda no meio do passo `cai_no`. Devolve de que passo ela partiu."""
        teste, saida, partiu = self, os.path.join(d, "rodada-1"), []

        class Treino:
            state = mock.Mock(log_history=[])

            @staticmethod
            def save_pretrained(pasta, selected_adapters):
                teste.escreve(pasta, adapter_config__json="{}", adapter_model__safetensors="pesos")

            def train(self, resume_from_checkpoint=None):
                feitos = 0
                if resume_from_checkpoint:
                    with open(os.path.join(resume_from_checkpoint, "trainer_state.json"), encoding="utf-8") as fh:
                        feitos = json.load(fh)["global_step"]
                partiu.append(feitos)
                for passo in range(feitos + 1, 5):
                    for k in range(2):
                        with open(os.path.join(saida, "episodios.jsonl"), "a", encoding="utf-8") as fh:
                            fh.write(json.dumps(dict(passo=passo, k=k)) + "\n")
                        if passo == cai_no:
                            raise KeyboardInterrupt
                    if passo in salva_no:
                        with tempfile.TemporaryDirectory() as pasta:
                            teste.escreve(pasta, trainer_state__json=json.dumps(dict(global_step=passo)),
                                          optimizer__pt="x" * 10**4)
                            self.guarda(pasta, passo)

        def reforco(a, local, guarda):
            treino = Treino()
            treino.guarda, treino.model = guarda, treino
            return treino
        with mock.patch("lora.treinar.reforco", reforco), mock.patch("lora.treinar.version", lambda p: "0"), \
                mock.patch("lora.treinar.placa", lambda: None), contextlib.redirect_stdout(io.StringIO()):
            treinar.main(["--saida", saida, *argv])
        return partiu[0] if partiu else None

    def lidos(self, d):
        with open(os.path.join(d, "rodada-1", "episodios.jsonl"), encoding="utf-8") as fh:
            return [(x["passo"], x["k"]) for x in map(json.loads, fh)]

    def test_an_interrupted_stage_goes_on_from_its_last_checkpoint(self):
        """Uma etapa de reforço pode durar mais que uma sessão do Colab: repetir o comando continua do último ponto, e
        os episódios jogados depois dele saem do registro, porque vão ser jogados de novo."""
        todos = [(passo, k) for passo in (1, 2, 3, 4) for k in (0, 1)]
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyboardInterrupt):
                self.etapa(d, cai_no=4, salva_no=(1, 2))
            self.assertEqual(self.lidos(d), todos[:7])
            with self.assertRaises(KeyboardInterrupt):
                self.etapa(d, cai_no=4, salva_no=(3,))
            self.assertEqual(self.etapa(d), 3)
            self.assertEqual(self.lidos(d), todos)
            with open(os.path.join(d, "rodada-1", "rodada.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["retomadas"], 2)
            self.assertIsNone(self.etapa(d))                                    # terminou: repetir não faz nada
            self.assertEqual(self.lidos(d), todos)
            with self.assertRaisesRegex(SystemExit, "outros argumentos.*grupo"):
                self.etapa(d, argv=("--passos", "4", "--grupo", "4"))

    def test_a_checkpoint_cut_by_the_fall_is_not_used(self):
        """São dois arquivos fixos, reescritos um de cada vez: se a queda corta a cópia, sobra o anterior."""
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyboardInterrupt):
                self.etapa(d, cai_no=4, salva_no=(1, 2, 3))
            pontos = sorted(x for x in os.listdir(d) if x.endswith(".zip"))
            self.assertEqual(len(pontos), 2)                                       # nada se apaga nem se acumula
            a = treinar.argumentos(["--saida", os.path.join(d, "rodada-1"), "--passos", "4", "--grupo", "2"])
            novo = treinar.retomada(a)
            self.assertEqual(novo["passo"], 3)
            os.truncate(novo["arquivo"], os.path.getsize(novo["arquivo"]) // 2)
            self.assertEqual(treinar.retomada(a)["passo"], 2)
            self.assertEqual(self.etapa(d), 2)

    def test_a_checkpoint_only_serves_the_stage_that_made_it(self):
        """As etapas de um laço dividem os dois arquivos: o ponto de uma não pode virar o começo de outra."""
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyboardInterrupt):
                self.etapa(d, cai_no=3, salva_no=(2,))
            os.makedirs(os.path.join(d, "rodada-2"))
            with open(os.path.join(d, "rodada-2", "episodios.jsonl"), "w", encoding="utf-8") as fh:
                fh.write("{}\n")
            for pasta, passos, serve in (("rodada-1", "4", True), ("rodada-2", "4", False), ("rodada-1", "5", False)):
                a = treinar.argumentos(["--saida", os.path.join(d, pasta), "--passos", passos, "--grupo", "2"])
                self.assertEqual(bool(treinar.retomada(a)), serve, (pasta, passos))
            with self.assertRaisesRegex(SystemExit, "já tem episódios"):
                self.etapa(d, argv=("--passos", "4", "--grupo", "2", "--taxa", "0.1"))

    def test_the_loop_keeps_the_folder_a_checkpoint_can_continue(self):
        """O laço tira do lugar o que ficou pela metade, menos quando há de onde continuar."""
        with tempfile.TemporaryDirectory() as d:
            argv = ["--rodada", "1", "--semente", "0", "--passos", "4", "--grupo", "2"]
            with self.assertRaises(KeyboardInterrupt):
                self.etapa(d, cai_no=3, salva_no=(2,), argv=argv)
            chamadas = []
            with mock.patch("lora.rodadas.subprocess.run", lambda cmd, check: chamadas.append(cmd)):
                rodadas.chamar(["--passos", "4", "--grupo", "2"], 0)[0](os.path.join(d, "rodada-1"), None, 1)
            self.assertEqual(len(chamadas), 1)
            self.assertEqual([x for x in os.listdir(d) if "interrompida" in x], [])

    def test_the_colab_notebook_uses_options_that_exist(self):
        """Nenhum teste roda o notebook. Ao menos os comandos dele têm de existir aqui, com estes argumentos."""
        with open(os.path.join(os.path.dirname(treinar.__file__), "colab.ipynb"), encoding="utf-8") as fh:
            linhas = [x.strip() for c in json.load(fh)["cells"] if c["cell_type"] == "code" for x in c["source"]]
        cmds = [shlex.split(re.sub(r"{\w+}", "1", x)) for x in linhas if x.startswith("!python3 -m lora.")]
        self.assertEqual([c[2] for c in cmds], ["lora.treinar", "lora.treinar", "lora.rodadas", "lora.rodadas"])
        for _, _, _, *args in cmds[:2]:
            treinar.argumentos(args)
        treinar.argumentos(["--saida", "x", *cmds[2][cmds[2].index("--") + 1:]])

    def rodar(self, forca, **kw):
        """O laço com um modelo de mentira, em que cada adaptador vale o ganho `forca(rodada, de onde partiu)`."""
        valor, feitos = {None: 10, "começo": 10}, []

        def treina(saida, de, rodada):
            feitos.append((os.path.basename(saida), de and os.path.basename(de)))
            valor[saida] = forca(rodada, valor[de])

        def valida(adaptador, rodada):
            base = dict.fromkeys(("betrayed", "false_cases", "lies", "bankrupt", "unpaid"), 0)
            return [dict(base, cenario=PADRAO, seed=s, G=valor[adaptador] + s % 3, gt=valor[adaptador] + s % 3,
                         mercado=0) for s in range(8)]
        with tempfile.TemporaryDirectory() as d:
            historia = rodadas.rodadas(d, 3, treina, valida, **kw)
            with open(os.path.join(d, "rodadas.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), historia)                                    # a trajetória inteira fica
        return feitos, historia

    def test_each_round_starts_from_the_accepted_version(self):
        """Recursivo: os dados da rodada seguinte vêm do modelo que a anterior produziu, se ele foi aceito."""
        feitos, historia = self.rodar(lambda r, antes: antes + (5 if r != 2 else -3))
        self.assertEqual(feitos, [("rodada-1", None), ("rodada-2", "rodada-1"), ("rodada-3", "rodada-1")])
        self.assertEqual([h["aceita"] for h in historia], [True, False, True])
        self.assertIn("não há ganho", historia[1]["motivos"][0])
        self.assertEqual([h["G"] for h in historia], [[10.875, 15.875], [15.875, 12.875], [15.875, 20.875]])

    def test_the_control_always_starts_from_the_beginning(self):
        """O controle gasta o mesmo e não encadeia: é o proponente congelado em v0 do §7.3."""
        for comeco in (None, "começo"):
            feitos, historia = self.rodar(lambda r, antes: antes + 5 + (r == 3), inicio=comeco, controle=True)
            self.assertEqual(feitos, [(f"rodada-{r}", comeco) for r in (1, 2, 3)])
            self.assertEqual([h["aceita"] for h in historia], [True, False, True])


if __name__ == "__main__":
    unittest.main()
