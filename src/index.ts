/**
 * OpenPigeon — integrate GamePigeon into any iMessage agent, in a few lines.
 *
 * Provider-agnostic codec for GamePigeon iMessage games + send/receive adapters
 * for Blooio, Linq, and Photon. No AI, no SQLite, no Mac: you receive moves from
 * your provider's webhook/stream and reply with a URL.
 *
 *   import * as op from "openpigeon";
 *
 *   const inbound = op.fromWebhook(req.body);          // Linq
 *   const inbound = op.fromPhotonMessage(message);     // Photon
 *   if (inbound) {
 *     const m = inbound.move;
 *     m.game; m.state; m.turn;
 *     const url = m.reply({ botId: "ME", state: m.state });
 *     await new op.Linq({ token }).send(url, { to: inbound.replyTo! });
 *   }
 *
 *   op.invite("sea_battle");   // { url, id, ... }
 *   op.read(url);              // decode any URL
 */

import "./games/index.ts"; // registers all game specs

import { Inbound } from "./inbound.ts";
import { Blooio } from "./providers/blooio.ts";
import { Linq } from "./providers/linq.ts";
import { Photon } from "./providers/photon.ts";
import { allSpecs } from "./registry.ts";

export { read, toHttps, Move } from "./move.ts";
export type { ReplyOpts } from "./move.ts";
export { invite, genId } from "./invite.ts";
export type { Invite } from "./invite.ts";
export { Inbound, extractUrl, fromObject } from "./inbound.ts";
export { register, byName, byToken, allSpecs } from "./registry.ts";
export type { GameSpec } from "./registry.ts";
export { Blooio, Linq, Photon };
export * as identity from "./identity.ts";
export * as games from "./games/index.ts";

/** {friendlyName: tokens[]} for every registered game. */
export function gameList(): Record<string, string[]> {
  const out: Record<string, string[]> = {};
  for (const s of allSpecs()) out[s.name] = s.tokens;
  return out;
}

/** Parse a Linq webhook body into an Inbound (or null if not GamePigeon). */
export function fromWebhook(body: unknown): Inbound | null {
  return Linq.fromWebhook(body);
}

/** Parse a Photon (spectrum-ts) message into an Inbound (or null). */
export function fromPhotonMessage(message: unknown): Inbound | null {
  return Photon.fromMessage(message);
}

/** Parse a Blooio webhook body into an Inbound (or null if not GamePigeon). */
export function fromBlooioWebhook(body: unknown): Inbound | null {
  return Blooio.fromWebhook(body);
}
