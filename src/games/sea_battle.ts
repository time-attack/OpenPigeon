/**
 * Sea Battle / Battleship (game = sea). Most state is in ENVELOPE fields.
 * Inner seps in the envelope: %7C='|', %26='&'.
 *   ships1/ships2: ships joined by '|', each "pos:x,y&num:<hits>&rot:r".
 *   bullets1/bullets2: flat size*size grid of 0/1 shots (comma list).
 *   replay: '|'-separated list of shots "<col>,<row>".
 *
 * state = { size, shots:[[c,r]], last_shot:[c,r]|null,
 *           ships1:[{pos,hits,rot}], ships2, bullets1:number[], bullets2 }
 * to_env() re-encodes ships (reversible). Full-message byte-exactness is
 * guaranteed by the envelope layer regardless.
 */
import { register } from "../registry.ts";

const PIPE = "%7C", AMP = "%26";

function decShips(raw: string) {
  const ships: any[] = [];
  if (!raw) return ships;
  for (const chunk of raw.split(PIPE)) {
    if (!chunk) continue;
    const ship: any = { pos: null, hits: [], rot: 0 };
    for (const kv of chunk.split(AMP)) {
      if (kv.startsWith("pos:")) ship.pos = kv.slice(4).split(",").filter((x) => x !== "").map((x) => parseInt(x, 10));
      else if (kv.startsWith("num:")) ship.hits = kv.slice(4).split(",").filter((x) => x !== "").map((x) => parseInt(x, 10));
      else if (kv.startsWith("rot:")) ship.rot = parseInt(kv.slice(4), 10);
    }
    ships.push(ship);
  }
  return ships;
}
function encShips(ships: any[]) {
  return ships.map((s) =>
    `pos:${s.pos.join(",")}${AMP}num:${s.hits.join(",")}${AMP}rot:${Math.trunc(s.rot)}`).join(PIPE);
}
const decGrid = (raw: string) => (raw !== "" ? raw.split(",") : []);
const toInt = (xs: string[]) => xs.filter((x) => x !== "").map((x) => parseInt(x, 10));

export function parse(replay: string, env: Record<string, string>) {
  const shots: number[][] = [];
  if (replay) for (const seg of replay.split("|")) {
    const p = seg.split(",");
    if (p.length >= 2) shots.push([parseInt(p[0], 10), parseInt(p[1], 10)]);
  }
  return {
    size: parseInt(env.size || "0", 10) || 0,
    shots,
    last_shot: shots.length ? shots[shots.length - 1] : null,
    ships1: decShips(env.ships1 || ""),
    ships2: decShips(env.ships2 || ""),
    bullets1: toInt(decGrid(env.bullets1 || "")),
    bullets2: toInt(decGrid(env.bullets2 || "")),
  };
}

export function build(state: any, _env: Record<string, string>): string {
  let shots = state.shots;
  if (shots == null && state.last_shot) shots = [state.last_shot];
  return (shots ?? []).map((s: number[]) => `${s[0]},${s[1]}`).join("|");
}

export function to_env(state: any): Record<string, string> {
  return { ships1: encShips(state.ships1), ships2: encShips(state.ships2) };
}

register({ name: "sea_battle", tokens: ["sea"], players: 2, parse, build, doc: "Sea Battle" });
