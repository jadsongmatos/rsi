// O leitor do swarmfs lê os posts do simulador, e os pareceres seguem as regras dele? Lê RSI_POSTS, escrito por
// ../../v2.11/a2afs/exportar.py: o texto de cada post de seis episódios.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { isAgentId } from "../src/a2a.ts";
import { reviewIn, subjectOf, verdictOf } from "../src/board/review.ts";
import { entryText, parseEntry } from "../src/message.ts";
import { formatEntry, parseNdb } from "../src/ndb.ts";

type Posts = { politica: string; posts: { texto: string; seq: number; para: number; ref: number | null; registros: [string, string][][] }[] }[];
const runs: Posts = JSON.parse(readFileSync(process.env.RSI_POSTS ?? "", "utf8"));
const pareceres: Record<string, number> = {};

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
			const what = /^assunto=(mediar|arbitrar)\b/.exec(e.text)?.[1];
			if (what && e.kind !== "reject") {
				expect(reviewIn(e.kind, e.review!)).toBe(e.review); // a regra de lá: o pedido diz o que conferir, a resposta o que achou
				if (e.kind === "brief") {
					expect(subjectOf(e.review)).toEqual({ task: e.ref });
					expect(seen.get(e.ref!)).toMatchObject({ kind: "brief", text: expect.stringMatching(/^assunto=tarefa\b/) });
				} else {
					expect(verdictOf(e.review)).toEqual({ good: /\bvalor="?B\b/.test(e.text) });
					pareceres[`${what} ${e.review}`] = (pareceres[`${what} ${e.review}`] ?? 0) + 1;
				}
			} else expect(e.review).toBeUndefined();
			seen.set(e.seq, e);
		}
	});

test("os seis episódios têm os dois pareceres, na mediação e na arbitragem", () => {
	console.info(pareceres);
	expect(Object.keys(pareceres).sort()).toEqual(["arbitrar fault", "arbitrar good", "mediar fault", "mediar good"]);
});
