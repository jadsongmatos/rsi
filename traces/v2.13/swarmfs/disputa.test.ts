// O swarmfs de verdade roda quatro agentes roteirizados, três que executam e um que modera, e `disputa.py` faz o papel
// de A: pede as tarefas e, na disputa, pede ao moderador que as confira. Nenhum modelo de verdade roda.
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { expect, it } from "vitest";
import { type Script, StubModel, stubAgentEnv } from "./helpers/stub-model.ts";

const MODEL = { id: "Qwen/Qwen3.8-27B:wafer", provider: "huggingface" };
const bash = (command: string) => ({ tool: "bash", args: { command } });
// Um commit feito no mesmo segundo do pedido não conta como entrega da tarefa. SEM_ESPERA=1 mostra isso: veja o README.
const ESPERA = process.env.SEM_ESPERA ? "" : "sleep 1.1; ";
const entrega: Record<string, [string, number]> = { "executor-1": ["certo", 42], "executor-2": ["errado", 1] };

const script: Script = (r) => {
	const seen = JSON.stringify(r.messages);
	if (r.member in entrega && seen.includes("assunto=tarefa") && !seen.includes("valor=pronto")) {
		const [nome, x] = entrega[r.member]!;
		const branch = /git push \. HEAD:(\S+?)`/.exec(r.system)?.[1];
		if (!seen.includes("saiu-ok"))
			return bash(`${ESPERA}git merge -q --ff-only ${branch} && printf 'x = ${x}\n' > ${nome}.py && git add ${nome}.py && git commit -qm "Entrega ${nome}" && git push -q . HEAD:${branch} && echo saiu-$(echo ok)`);
		return { tool: "post_message", args: { text: "assunto=tarefa valor=pronto", kind: "result" } };
	}
	// Como o swarmfs mostra o pedido a quem confere: "#8 @user → @moderador [brief] (re #6, a review of #6)".
	const asked = [...seen.matchAll(/#(\d+) @user → @moderador \[brief\] \(re #\d+, a review of #\d+\)\\+nassunto=mediar caso=(\w+)/g)].at(-1);
	if (r.member === "moderador" && asked) {
		const [, n, caso] = asked;
		const posted = [...seen.matchAll(new RegExp(`ref\\\\*":${n}\\b`, "g"))].length;
		const say = (valor: string, review: string) => ({ tool: "post_message", args: { text: `assunto=mediar valor=${valor}`, kind: "result", review, ref: Number(n) } });
		if (caso === "certo" && !posted) return say("B", "good"); // sem ter rodado nada: o swarmfs tem de recusar
		if (posted > (caso === "certo" ? 1 : 0)) return { tool: "swarm_wait" };
		const ran = /vale-(sim|nao)/.exec((seen.split(`import ${caso};`)[1] ?? "").replace(/echo vale-\w+/g, ""))?.[1];
		if (!ran) return bash(`python3 -B -c "import ${caso}; assert ${caso}.x == 42" 2>/dev/null && echo vale-sim || echo vale-nao`);
		return ran === "sim" ? say("B", "good") : say("A", "fault");
	}
	return { tool: "swarm_wait" };
};

it("o moderador confere a tarefa, e o parecer é o veredito do rsi", async () => {
	const stub = new StubModel(script);
	const url = await stub.start();
	const home = mkdtempSync(join(tmpdir(), "swarm-disputa-home-"));
	const cwd = mkdtempSync(join(tmpdir(), "swarm-disputa-repo-"));
	const g = (...a: string[]) => execFileSync("git", a, { cwd, stdio: "pipe" });
	g("init", "-q", "-b", "main"); g("config", "user.email", "t@example.com"); g("config", "user.name", "t");
	writeFileSync(join(cwd, "README.md"), "oi\n"); g("add", "."); g("commit", "-qm", "init");
	mkdirSync(join(cwd, ".pi"), { recursive: true });
	writeFileSync(join(cwd, ".pi", "swarm.json"), JSON.stringify({ coordinator: false }));
	const members = [1, 2, 3].map((n) => ({ id: `executor-${n}`, role: "worker", brief: "Espere pedidos." }));
	writeFileSync(join(cwd, "plano.json"), JSON.stringify({ id: "disputa", goal: "Atender pedidos", noCoordinator: true, model: MODEL, members: [...members, { id: "moderador", role: "verifier", brief: "Confira o que lhe pedirem." }] }));
	const args = ["--mode", "rpc", "--no-session", "--no-extensions", "-e", resolve("src/index.ts"), "--provider", MODEL.provider, "--model", MODEL.id];
	const child = spawn(process.execPath, [process.env.PI_CLI as string, ...args], { cwd, env: { PATH: process.env.PATH, ...stubAgentEnv(home, url) }, stdio: ["pipe", "pipe", "pipe"] });
	let out = "", err = "";
	child.stderr.on("data", (d) => { err += d; });
	child.stdout.on("data", (d) => {
		out += d;
		for (const line of String(d).split("\n")) {
			try {
				const rec = JSON.parse(line);
				if (rec.type === "extension_ui_request" && rec.method === "select") child.stdin.write(`${JSON.stringify({ type: "extension_ui_response", id: rec.id, value: rec.options[0] })}\n`);
			} catch {}
		}
	});
	try {
		child.stdin.write(`${JSON.stringify({ id: "1", type: "prompt", message: `/swarm plan ${join(cwd, "plano.json")}` })}\n`);
		const reg = join(home, ".pi/agent/ndb/presence");
		let addr: string | undefined;
		for (const end = Date.now() + 40_000; !addr && Date.now() < end; await new Promise((r) => setTimeout(r, 200)))
			addr = existsSync(reg) ? /addr=unix!(\S+)/.exec(readFileSync(reg, "utf8"))?.[1] : undefined;
		if (!addr) throw new Error(`sem endereço; stderr ${err.slice(-1500)}; stdout ${out.slice(-2500)}`);
		const py = spawn("python3", ["-I", process.env.DISPUTA_PY as string, addr.replace(/swarm$/, "user"), ...(ESPERA ? [] : ["--no-segundo"])], { stdio: "pipe" });
		let p = ""; py.stdout.on("data", (d) => { p += d; }); py.stderr.on("data", (d) => { p += d; });
		const code = await new Promise((r) => py.on("close", r));
		if (process.env.SAIDA) writeFileSync(process.env.SAIDA, p);
		expect(code).toBe(0);
		expect([...p.matchAll(/^tarefa: (.+)$/gm)].map((m) => m[1])).toEqual(["completed", "completed", "input-required"]);
		expect([...p.matchAll(/parecer: (\w+), .* → (\w) vence/g)].map((m) => m.slice(1))).toEqual([["good", "B"], ["fault", "A"], ["fault", "A"]]);
		expect(JSON.stringify(stub.requests)).toContain("Post not sent: a review is of the commit that your last command ran at");
	} finally {
		child.stdin.end(); child.kill("SIGTERM"); await stub.stop();
	}
}, 110_000);
