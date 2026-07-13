/**
 * Darts (game = darts).
 *
 * replay = "state:A,B|move:R|...|state:A,B" — leading/trailing state = countdown
 * scores before/after the turn; each move R = "i,x,y,points,segment,mult".
 * mult: 0=single, 2=double, 3=triple.
 *
 * state = { scores:[A,B], scores_end:[A,B],
 *           throws:[{index,x,y,points,segment,mult,ring}] }
 */
import { register } from "../registry.ts";

const f6 = (n: number) => (Object.is(n, -0) ? "-0.000000" : n.toFixed(6));
const RING: Record<number, string> = { 0: "single", 2: "double", 3: "triple" };

const scores = (seg: string) => seg.split("state:")[1].split(",").map((x) => parseInt(x, 10));
const scoresStr = (v: number[]) => "state:" + v.map((x) => String(Math.trunc(x))).join(",");

function throwOf(rec: string) {
  const p = rec.split(",");
  const m = parseInt(p[5], 10);
  return {
    index: parseInt(p[0], 10), x: +p[1], y: +p[2],
    points: parseInt(p[3], 10), segment: parseInt(p[4], 10), mult: m,
    ring: parseInt(p[3], 10) === 0 && parseInt(p[4], 10) === 0 ? "miss" : (RING[m] ?? "?"),
  };
}
const throwStr = (t: any) =>
  `move:${Math.trunc(t.index)},${f6(t.x)},${f6(t.y)},${Math.trunc(t.points)},${Math.trunc(t.segment)},${Math.trunc(t.mult)}`;

export function parse(replay: string, _env: Record<string, string>) {
  const segs = replay.split("|");
  const states = segs.filter((s) => s.startsWith("state:"));
  const throws = segs.filter((s) => s.startsWith("move:")).map((s) => throwOf(s.slice(5)));
  const sc = states.length ? scores(states[0]) : [0, 0];
  const end = states.length > 1 ? scores(states[states.length - 1]) : [...sc];
  return { scores: sc, scores_end: end, throws };
}

export function build(state: any, _env: Record<string, string>): string {
  return [
    scoresStr(state.scores),
    ...state.throws.map(throwStr),
    scoresStr(state.scores_end ?? state.scores),
  ].join("|");
}

register({ name: "darts", tokens: ["darts"], players: 2, parse, build, doc: "Darts" });
