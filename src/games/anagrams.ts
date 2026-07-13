/**
 * Anagrams (game = anagrams) — make words from a letter pool. State is in
 * ENVELOPE fields (replay empty). Inner sep %7C='|'.
 *   letters: scramble pool. words_list1/2: '|'-joined found words. score1/2, winner.
 *
 * state = { letters, lang, players:[{score,count,words}], winner }
 * to_env() re-encodes the word lists (reversible).
 */
import { register } from "../registry.ts";

const PIPE = "%7C";
function decWords(raw: string): [string[], boolean] {
  const dec = raw.split(PIPE).join("|");
  return [dec.split("|").filter((w) => w), dec.endsWith("|")];
}
const encWords = (words: string[], trailing: boolean) => words.join(PIPE) + (trailing ? PIPE : "");

export function parse(_replay: string, env: Record<string, string>) {
  const players = ["1", "2"].map((i) => {
    const [words, trailing] = decWords(env["words_list" + i] || "");
    return {
      score: parseInt(env["score" + i] || "0", 10) || 0,
      count: parseInt(env["words" + i] || "0", 10) || 0,
      words, _trailing: trailing,
    };
  });
  return { letters: env.letters || "", lang: env.lang || "", players, winner: env.winner || "" };
}

export function build(_state: any, _env: Record<string, string>): string {
  return "";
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

register({ name: "anagrams", tokens: ["anagrams"], players: 2, parse, build, doc: "Anagrams" });
