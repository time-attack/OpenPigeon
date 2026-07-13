/**
 * Word Hunt (game = hunt) — Boggle-style grid. State is in ENVELOPE fields
 * (replay empty). Inner sep %7C='|'.
 *   letters: grid letters (16 chars => 4x4). words_list1/2: '|'-joined words.
 *   score1/2, words1/2 (counts), winner.
 *
 * state = { letters, grid:string[][], lang, players:[{score,count,words}], winner }
 * to_env() re-encodes the word lists (reversible).
 */
import { register } from "../registry.ts";

const PIPE = "%7C";
function decWords(raw: string): [string[], boolean] {
  const dec = raw.split(PIPE).join("|");
  return [dec.split("|").filter((w) => w), dec.endsWith("|")];
}
const encWords = (words: string[], trailing: boolean) => words.join(PIPE) + (trailing ? PIPE : "");

function grid(letters: string): string[][] {
  const n = letters.length, s = Math.round(Math.sqrt(n));
  if (s * s === n && s > 0) return Array.from({ length: s }, (_, r) => letters.slice(r * s, (r + 1) * s).split(""));
  return [];
}

export function parse(_replay: string, env: Record<string, string>) {
  const players = ["1", "2"].map((i) => {
    const [words, trailing] = decWords(env["words_list" + i] || "");
    return {
      score: parseInt(env["score" + i] || "0", 10) || 0,
      count: parseInt(env["words" + i] || "0", 10) || 0,
      words, _trailing: trailing,
    };
  });
  const letters = env.letters || "";
  return { letters, grid: grid(letters), lang: env.lang || "", players, winner: env.winner || "" };
}

export function build(_state: any, _env: Record<string, string>): string {
  return ""; // Word Hunt carries no replay; state is in the envelope
}

export function to_env(state: any): Record<string, string> {
  const out: Record<string, string> = {};
  ["1", "2"].forEach((i, idx) => {
    const pl = state.players[idx];
    out["words_list" + i] = encWords(pl.words, pl._trailing ?? true);
    out["score" + i] = String(pl.score);
    out["words" + i] = String(pl.count);
  });
  out.letters = state.letters;
  return out;
}

register({ name: "word_hunt", tokens: ["hunt"], players: 2, parse, build, doc: "Word Hunt" });
