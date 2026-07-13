/**
 * Archery (game = archery).
 *
 * replay = "state:<S>|move:<M>|...|state:<S>" — leading/trailing 5-int state
 * before/after the turn; each move = "<player>,<x>,<y>,<z>" (x,y aim, z draw).
 *
 * state = { state_before:number[], state_after:number[],
 *           throws:[{player,x,y,z}] }
 */
import { register } from "../registry.ts";

const f6 = (n: number) => (Object.is(n, -0) ? "-0.000000" : n.toFixed(6));
const ints = (s: string) => s.split(",").filter((x) => x !== "").map((x) => parseInt(x, 10));

export function parse(replay: string, _env: Record<string, string>) {
  let before: number[] = [], after: number[] = [];
  const throws: any[] = [];
  let seenState = false;
  for (const part of replay.split("|")) {
    if (part.startsWith("state:")) {
      const vals = ints(part.slice("state:".length));
      if (!seenState) { before = vals; seenState = true; } else after = vals;
    } else if (part.startsWith("move:")) {
      const p = part.slice("move:".length).split(",");
      throws.push({ player: parseInt(p[0], 10), x: +p[1], y: +p[2], z: +p[3] });
    }
  }
  return { state_before: before, state_after: after, throws };
}

export function build(state: any, _env: Record<string, string>): string {
  const parts = ["state:" + state.state_before.map((v: number) => String(Math.trunc(v))).join(",")];
  for (const t of state.throws) parts.push(`move:${Math.trunc(t.player)},${f6(t.x)},${f6(t.y)},${f6(t.z)}`);
  parts.push("state:" + state.state_after.map((v: number) => String(Math.trunc(v))).join(","));
  return parts.join("|");
}

register({ name: "archery", tokens: ["archery"], players: 2, parse, build, doc: "Archery" });
