/**
 * Cup Pong / Beer Pong (game token = "beer").
 *
 * replay = "board:<cups1>&<cups2> | move:<path><status?>&<markers> | ... | board:..."
 *   board: two comma lists of cup indices still standing (0-9 rack), per player.
 *   move: `path` = fixed 6-char trajectory-sample records (kept verbatim, exact
 *         numeric decode not pinned); optional trailing status digit; then a
 *         "&"-list of integer markers (event ticks).
 *
 * state = { board_start:{cups1,cups2}, throws:[{records,status,markers}],
 *           board_end:{cups1,cups2} }   or   { raw } for non-canonical replays.
 */
import { register } from "../registry.ts";

const cups = (s: string) => (s ? s.split(",").map((x) => parseInt(x, 10)) : []);
const cupsStr = (l: number[]) => l.map(String).join(",");
const parseBoard = (seg: string) => {
  const [a, b] = seg.slice("board:".length).split(/&(.*)/s);
  return { cups1: cups(a), cups2: cups(b ?? "") };
};
const buildBoard = (b: any) => `board:${cupsStr(b.cups1)}&${cupsStr(b.cups2)}`;

function parseMove(seg: string) {
  const body = seg.slice("move:".length);
  const idx = body.lastIndexOf("&");
  let head = idx < 0 ? body : body.slice(0, idx);
  const tail = idx < 0 ? "" : body.slice(idx + 1);
  const markers = tail ? tail.split(",").map((x) => parseInt(x, 10)) : [];
  let status: number | null = null;
  if (head.length % 6 === 1) { status = parseInt(head.slice(-1), 10); head = head.slice(0, -1); }
  const records: string[] = [];
  for (let i = 0; i < head.length; i += 6) records.push(head.slice(i, i + 6));
  return { records, status, markers };
}
function buildMove(m: any) {
  let head = m.records.join("");
  if (m.status !== null && m.status !== undefined) head += String(m.status);
  return `move:${head}&${m.markers.map(String).join(",")}`;
}

export function parse(replay: string, _env: Record<string, string>) {
  const segs = replay.split("|");
  const boards = segs.filter((s) => s.startsWith("board:"));
  const moves = segs.filter((s) => s.startsWith("move:"));
  if (segs.length < 2 || boards.length !== 2 || boards.length + moves.length !== segs.length
    || !segs[0].startsWith("board:") || !segs[segs.length - 1].startsWith("board:")) {
    return { raw: replay };
  }
  return {
    board_start: parseBoard(segs[0]),
    throws: moves.map(parseMove),
    board_end: parseBoard(segs[segs.length - 1]),
  };
}

export function build(state: any, _env: Record<string, string>): string {
  if ("raw" in state) return state.raw;
  return [buildBoard(state.board_start), ...state.throws.map(buildMove), buildBoard(state.board_end)].join("|");
}

register({ name: "cup_pong", tokens: ["beer"], players: 2, parse, build, doc: "Cup Pong" });
