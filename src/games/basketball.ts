/**
 * Basketball (game = basketball).
 *
 * replay = "|"-joined shot records "<t>,<arc>,<spin>,<made>" (arc = 3-decimal
 * float; made 0/1). replay2/3/4 in the envelope carry other shot sets and ride
 * along untouched on reply; surfaced read-only under state.extra.
 *
 * state = { shots:[{t,arc,spin,made}], extra:{replay2,replay3,replay4} }
 */
import { register } from "../registry.ts";

const f3 = (n: number) => (Object.is(n, -0) ? "-0.000" : n.toFixed(3));

function shots(s: string) {
  const out: any[] = [];
  for (const rec of s.split("|")) {
    if (!rec) continue;
    const f = rec.split(",");
    if (f.length < 4) continue;
    out.push({ t: parseInt(f[0], 10), arc: +f[1], spin: parseInt(f[2], 10), made: parseInt(f[3], 10) });
  }
  return out;
}
const shotsStr = (arr: any[]) =>
  arr.map((s) => `${Math.trunc(s.t)},${f3(s.arc)},${Math.trunc(s.spin)},${Math.trunc(s.made)}`).join("|");

export function parse(replay: string, env: Record<string, string>) {
  const dec = (s: string) => s.split("%7C").join("|").split("%26").join("&");
  const extra: Record<string, any> = {};
  for (const k of ["replay2", "replay3", "replay4"]) {
    if (env[k]) extra[k] = shots(dec(env[k]));
  }
  return { shots: shots(replay), extra };
}

export function build(state: any, _env: Record<string, string>): string {
  return shotsStr(state.shots);
}

register({ name: "basketball", tokens: ["basketball"], players: 2, parse, build, doc: "Basketball" });
