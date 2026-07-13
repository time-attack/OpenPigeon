/**
 * Mini Golf (game = golf).
 *
 * replay = the sender's complete stroke log: "hole0|hole1|..." where each hole
 * is "shot0&shot1&..." and each shot is "power,angle" (both %f, 6 decimals).
 * The opponent's log lives in the `replay2` envelope field (inner-encoded) and
 * is decoded into `opponent_holes`; build reconstructs only `replay`.
 *
 * state = { holes: Shot[][], opponent_holes: Shot[][] }  (Shot = {power,angle})
 */
import { register } from "../registry.ts";

const f6 = (n: number) => (Object.is(n, -0) ? "-0.000000" : n.toFixed(6));
const shot = (rec: string) => ({ power: +rec.split(",")[0], angle: +rec.split(",")[1] });
const shotStr = (s: any) => `${f6(s.power)},${f6(s.angle)}`;

function parseLog(text: string) {
  const holes: any[][] = [];
  if (!text) return holes;
  for (const hole of text.split("|")) {
    const shots: any[] = [];
    for (const rec of hole.split("&")) {
      if ((rec.match(/,/g) || []).length === 1) shots.push(shot(rec));
    }
    holes.push(shots);
  }
  return holes;
}
const buildLog = (holes: any[][]) =>
  holes.map((hole) => hole.map(shotStr).join("&")).join("|");

export function parse(replay: string, env: Record<string, string>) {
  const opp = (env.replay2 || "").split("%7C").join("|").split("%26").join("&");
  return { holes: parseLog(replay), opponent_holes: parseLog(opp) };
}

export function build(state: any, _env: Record<string, string>): string {
  return buildLog(state.holes ?? []);
}

register({ name: "mini_golf", tokens: ["golf"], players: 2, parse, build, doc: "Mini Golf" });
