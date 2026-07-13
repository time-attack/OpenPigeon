/**
 * Connect 4 / Four in a Row (game = connect).
 *
 * replay = "board:<cells>|move:<col>,<row>,<player>"
 *   cells: flat 42 ints (0 empty, 1/2 players), ROW-MAJOR on a 7x6 board
 *   (index = row*7 + col). Board is the state BEFORE the move (move cell empty).
 *   `size` in the envelope is the win length (4), NOT a board dimension.
 *
 * state = { cells:number[], cols:7, rows:6, grid:number[][], move:{col,row,player}|null }
 */
import { register } from "../registry.ts";

export const COLS = 7;
export const ROWS = 6;

export function parse(replay: string, _env: Record<string, string>) {
  let cells: number[] = [];
  let move: { col: number; row: number; player: number } | null = null;
  for (const part of replay.split("|")) {
    if (part.startsWith("board:")) {
      cells = part.slice("board:".length).split(",").filter((x) => x !== "").map((x) => Math.trunc(+x));
    } else if (part.startsWith("move:")) {
      const m = part.slice("move:".length).split(",");
      if (m.length >= 3) move = { col: +m[0], row: +m[1], player: +m[2] };
    }
  }
  const rows = COLS ? Math.floor(cells.length / COLS) : 0;
  const grid = Array.from({ length: rows }, (_, r) => cells.slice(r * COLS, (r + 1) * COLS));
  return { cells, cols: COLS, rows, grid, move };
}

export function build(state: any, _env: Record<string, string>): string {
  let out = "board:" + state.cells.map((c: number) => String(Math.trunc(c))).join(",");
  if (state.move != null) out += `|move:${state.move.col},${state.move.row},${state.move.player}`;
  return out;
}

/** ASCII board (top row first): '.'=empty, 'X'=p1, 'O'=p2. */
export function render(state: any): string {
  const sym: Record<number, string> = { 0: ".", 1: "X", 2: "O" };
  return state.grid.map((row: number[]) => row.map((c) => sym[c] ?? "?").join(" ")).join("\n");
}

register({ name: "connect4", tokens: ["connect"], players: 2, parse, build, doc: "Connect 4" });
