// O leitor de posts do a2afs lê os posts do simulador do rsi? Lê RSI_POSTS, de `exportar.py`: o texto de cada post.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { isAgentId } from "../src/a2a.ts";
import { entryText, parseEntry } from "../src/message.ts";
import { formatEntry, parseNdb } from "../src/ndb.ts";

type Posts = { politica: string; posts: { texto: string; seq: number; para: number; ref: number | null; registros: [string, string][][] }[] }[];
const runs: Posts = JSON.parse(readFileSync(process.env.RSI_POSTS ?? "", "utf8"));

for (const run of runs)
	test(`${run.politica}: ${run.posts.length} posts`, () => {
		const seen = new Map<number, ReturnType<typeof parseEntry>>();
		for (const p of run.posts) {
			const e = parseEntry(p.texto);
			expect(entryText(e)).toBe(p.texto); // ida e volta, byte a byte
			expect([e.seq, e.to.length, e.ref ?? null]).toEqual([p.seq, p.para, p.ref]);
			for (const id of [e.from, ...e.to, ...(e.introduces ? [e.introduces] : [])]) expect(isAgentId(id), id).toBe(true);
			const nd = parseNdb(`${e.text}\n`); // o corpo é ndb, com os mesmos registros e atributos
			expect(nd.map((x) => x.flat().map((q) => q.attr))).toEqual(p.registros.map((r) => r.map(([k]) => k)));
			expect(nd.map(formatEntry).join("").trimEnd()).toBe(e.text);
			if (e.ref) expect(seen.has(e.ref)).toBe(true); // só se responde ao que já foi escrito
			if (e.kind === "result" || e.kind === "reject") expect(seen.get(e.ref!)?.kind).toBe("brief");
			seen.set(e.seq, e);
		}
	});
