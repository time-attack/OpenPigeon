/**
 * Word Bites (game = wordbites) — build words from letter tiles. State is in
 * ENVELOPE fields (replay empty). Inner seps %7C='|', %26='&'.
 *   letters: loose pool. level: pieces joined by '&', each "orient|x|y|letters".
 *   words_list1/2: '|'-joined found words. score1/2, winner.
 *
 * state = { letters, lang, pieces:[{orient,x,y,letters}],
 *           players:[{score,count,words}], winner }
 * to_env() re-encodes level + word lists (reversible).
 */
import { register } from "../registry.ts";

const PIPE = "%7C", AMP = "%26";
function decWords(raw: string): [string[], boolean] {
  const dec = raw.split(PIPE).join("|");
  return [dec.split("|").filter((w) => w), dec.endsWith("|")];
}
const encWords = (words: string[], trailing: boolean) => words.join(PIPE) + (trailing ? PIPE : "");

function decLevel(raw: string) {
  const pieces: any[] = [];
  if (!raw) return pieces;
  for (const chunk of raw.split(AMP)) {
    const f = chunk.split(PIPE);
    if (f.length >= 4) pieces.push({ orient: parseInt(f[0], 10), x: parseInt(f[1], 10), y: parseInt(f[2], 10), letters: f[3] });
  }
  return pieces;
}
const encLevel = (pieces: any[]) =>
  pieces.map((p) => `${Math.trunc(p.orient)}${PIPE}${Math.trunc(p.x)}${PIPE}${Math.trunc(p.y)}${PIPE}${p.letters}`).join(AMP);

export function parse(_replay: string, env: Record<string, string>) {
  const players = ["1", "2"].map((i) => {
    const [words, trailing] = decWords(env["words_list" + i] || "");
    return {
      score: parseInt(env["score" + i] || "0", 10) || 0,
      count: parseInt(env["words" + i] || "0", 10) || 0,
      words, _trailing: trailing,
    };
  });
  return {
    letters: env.letters || "", lang: env.lang || "",
    pieces: decLevel(env.level || ""), players, winner: env.winner || "",
  };
}

export function build(_state: any, _env: Record<string, string>): string {
  return "";
}

export function to_env(state: any): Record<string, string> {
  const out: Record<string, string> = { letters: state.letters, level: encLevel(state.pieces) };
  ["1", "2"].forEach((i, idx) => {
    const pl = state.players[idx];
    out["words_list" + i] = encWords(pl.words, pl._trailing ?? true);
    out["score" + i] = String(pl.score);
    out["words" + i] = String(pl.count);
  });
  return out;
}

register({ name: "wordbites", tokens: ["wordbites"], players: 2, parse, build, doc: "Word Bites" });
