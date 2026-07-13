/** Validate every game codec against real captured fixtures (byte-exact).
 *  Run: node test/codec.test.ts   (Node 22.18+/23.6+/24 — runs .ts directly) */

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import * as op from "../src/index.ts";
import { byName } from "../src/registry.ts";
import * as sea from "../src/games/sea_battle.ts";
import * as wh from "../src/games/word_hunt.ts";
import * as an from "../src/games/anagrams.ts";
import * as wb from "../src/games/wordbites.ts";

const HERE = dirname(fileURLToPath(import.meta.url));
const VEC = join(HERE, "vectors");

const REPLAY_GAMES = ["pool", "darts", "mini_golf", "connect4", "archery", "basketball", "cup_pong", "sea_battle"];
const ENV_GAMES: Record<string, { fields: string[]; toEnv: (s: any) => Record<string, string> }> = {
  sea_battle: { fields: ["ships1", "ships2"], toEnv: sea.to_env },
  word_hunt: { fields: ["words_list1", "words_list2", "score1", "score2", "letters"], toEnv: wh.to_env },
  anagrams: { fields: ["words_list1", "words_list2", "letters"], toEnv: an.to_env },
  wordbites: { fields: ["words_list1", "words_list2", "level", "letters"], toEnv: wb.to_env },
};

const moves = (g: string): any[] =>
  JSON.parse(readFileSync(join(VEC, g + ".json"), "utf8")).filter((x: any) => x.kind === "move");

let fails = 0;

console.log("replay round-trip  build(parse(raw)) == raw");
for (const g of REPLAY_GAMES) {
  const sp = byName(g)!;
  let ok = 0, tot = 0;
  for (const it of moves(g)) {
    const m = op.read(it.url);
    const raw = m.rawReplay;
    if (raw === "" && g !== "cup_pong") continue;
    tot++;
    if (sp.build!(sp.parse!(raw, m.env), m.env) === raw) ok++;
  }
  console.log(`  ${g.padEnd(11)} ${ok}/${tot} ${ok === tot ? "OK" : "FAIL"}`);
  if (ok !== tot) fails++;
}

console.log("envelope reversibility  toEnv(parse(...)) == env");
for (const [g, { fields, toEnv }] of Object.entries(ENV_GAMES)) {
  const sp = byName(g)!;
  let ok = 0, tot = 0;
  for (const it of moves(g)) {
    const m = op.read(it.url);
    const env = m.env;
    const out = toEnv(sp.parse!(m.rawReplay, env));
    tot++;
    if (fields.every((f) => !(f in env) || out[f] === env[f])) ok++;
  }
  console.log(`  ${g.padEnd(11)} ${ok}/${tot} ${ok === tot ? "OK" : "FAIL"}`);
  if (ok !== tot) fails++;
}

console.log(fails ? `\n${fails} FAILED` : "\nALL CODECS OK");
if (fails) process.exit(1);
