// Prova de conceito: o pi 1.10.0 do ciclo de RSI roda um enxame aprovado por RPC, e um Python só com a
// biblioteca padrão pede uma tarefa com prazo pelo soquete do usuário e acompanha a entrega.
import { execFileSync, spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { expect, it } from "vitest";
import { type Script, StubModel, stubAgentEnv } from "./helpers/stub-model.ts";

const script: Script = (r) => {
	const seen = JSON.stringify(r.messages);
	if (r.member === "coordinator") return { text: "ok" };
	if (r.step === 0) return { tool: "read_board" };
	if (r.member === "worker-1" && seen.includes("bug #42") && !seen.includes("ENTREGA-OK")) {
		const branch = /git push \. HEAD:(\S+?)`/.exec(r.system)?.[1];
		// o git guarda a hora do commit em segundos: no mesmo segundo do pedido, o a2afs não o conta como entrega
		if (!seen.includes("saiu-42"))
			return { tool: "bash", args: { command: `sleep 1.1; printf 'x = 42\n' > conserto.py && git add conserto.py && git commit -qm "Corrige o bug 42" && git push -q . HEAD:${branch} && echo saiu-$((40+2))` } };
		return { tool: "post_message", args: { text: "ENTREGA-OK: conserto.py", kind: "result" } };
	}
	return { tool: "swarm_wait" };
};

it("ponte", async () => {
	const stub = new StubModel(script);
	const url = await stub.start();
	const home = mkdtempSync(join(tmpdir(), "swarm-ponte-home-"));
	const cwd = mkdtempSync(join(tmpdir(), "swarm-ponte-repo-"));
	const g = (...a: string[]) => execFileSync("git", a, { cwd, stdio: "pipe" });
	g("init", "-q", "-b", "main"); g("config", "user.email", "t@example.com"); g("config", "user.name", "t");
	writeFileSync(join(cwd, "README.md"), "oi\n"); g("add", "."); g("commit", "-qm", "init");
	mkdirSync(join(cwd, ".pi"), { recursive: true });
	writeFileSync(join(cwd, ".pi", "swarm.json"), JSON.stringify({ coordinator: false }));
	writeFileSync(join(cwd, "plano.json"), JSON.stringify({ id: "ponte", goal: "Atender pedidos", noCoordinator: true, model: { id: "Qwen/Qwen3.8-27B:wafer", provider: "huggingface" }, members: [{ id: "worker-1", role: "worker", brief: "Espere pedidos." }, { id: "verifier", role: "verifier", brief: "Confira o que for entregue." }] }));
	const child = spawn(process.execPath, [process.env.PI_CLI as string, "--mode", "rpc", "--no-session", "--no-extensions", "-e", resolve("src/index.ts"), "--provider", "huggingface", "--model", "Qwen/Qwen3.8-27B:wafer"], { cwd, env: { PATH: process.env.PATH, ...stubAgentEnv(home, url) }, stdio: ["pipe", "pipe", "pipe"] });
	let out = "", err = "";
	child.stderr.on("data", (d) => { err += d; });
	child.stdout.on("data", (d) => {
		out += d;
		for (const line of String(d).split("\n")) {
			try {
				const rec = JSON.parse(line);
				if (rec.type === "extension_ui_request" && rec.method !== "setStatus") console.log("pergunta:", rec.method, rec.title ?? rec.message ?? "", JSON.stringify(rec.options ?? ""));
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
		console.log("versão do pi:", spawnSync(process.execPath, [process.env.PI_CLI as string, "--version"], { env: { PATH: process.env.PATH, HOME: home } }).stdout?.toString().trim(), "· endereço:", addr);
		const py = spawn("python3", ["-I", process.env.P9_PY as string, addr.replace(/swarm$/, "user")], { stdio: "pipe" });
		let p = ""; py.stdout.on("data", (d) => { p += d; }); py.stderr.on("data", (d) => { p += d; });
		const code = await new Promise((r) => py.on("close", r));
		console.log(p);
		expect(code).toBe(0);
		expect(p).toContain("state=completed");
		expect(p).toContain("file=conserto.py");
	} finally {
		child.stdin.end(); child.kill("SIGTERM"); await stub.stop();
	}
}, 100_000);
