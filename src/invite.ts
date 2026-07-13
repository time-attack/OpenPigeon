/** Fresh-game invites (plaintext https URLs). */

import { byName } from "./registry.ts";

const HOST = "https://gamepigeonapp.com/";
const B62 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";

export function genId(n: number): string {
  let s = "";
  const buf = new Uint8Array(n);
  (globalThis.crypto ?? require("crypto").webcrypto).getRandomValues(buf);
  for (let i = 0; i < n; i++) s += B62[buf[i] % 62];
  return s;
}

export interface Invite {
  url: string;
  id: string;
  player_id_new: string;
  game: string;
}

/**
 * Build a fresh-game invite for `game` (friendly name or token).
 * `anyVersion=true` sets ver/build=9999 to bypass the "opponent needs to
 * update" gate. `overrides` add/replace query params (e.g. size for connect4).
 */
export function invite(
  game: string,
  opts: { build?: number; anyVersion?: boolean; overrides?: Record<string, string | number> } = {},
): Invite {
  const spec = byName(game);
  const token = spec ? spec.tokens[0] : game;
  const id = genId(16);
  const playerId = genId(20);
  const params = new Map<string, string>();
  params.set("game", token);
  params.set("version", "5");
  params.set("tver", "5");
  if (opts.anyVersion) params.set("ver", "9999");
  params.set("num", "0");
  params.set("ios", "1");
  params.set("build", opts.anyVersion ? "9999" : String(opts.build ?? 19));
  params.set("player", "1");
  params.set("id", id);
  params.set("player_id_new", playerId);
  if (spec?.inviteParams) for (const [k, v] of Object.entries(spec.inviteParams)) params.set(k, v);
  if (opts.overrides) for (const [k, v] of Object.entries(opts.overrides)) params.set(k, String(v));
  const url = HOST + "?" + Array.from(params, ([k, v]) => `${k}=${v}`).join("&");
  return { url, id, player_id_new: playerId, game: token };
}
