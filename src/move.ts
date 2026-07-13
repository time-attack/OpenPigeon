/**
 * The Move object — what you get from `read(url)` / `fromWebhook(...)`.
 *
 *   const m = read(url);
 *   m.game;   // "connect4"
 *   m.state;  // plain object — "see the board"
 *   m.turn;   // whose turn is next
 *   const url2 = m.reply({ botId: "ME", state: modified });
 */

import * as env from "./envelope.ts";
import { byToken } from "./registry.ts";
import type { GameSpec } from "./registry.ts";

export interface ReplyOpts {
  botId: string;
  state?: any;
  replay?: string;
  env?: Record<string, string>;
  /** https carrier URL (required by Photon; Linq accepts either). */
  https?: boolean;
}

export class Move {
  readonly fields: env.Fields;
  readonly ver: number;
  readonly isInvite: boolean;
  readonly spec?: GameSpec;
  constructor(fields: env.Fields, ver: number, isInvite: boolean, spec?: GameSpec) {
    this.fields = fields;
    this.ver = ver;
    this.isInvite = isInvite;
    this.spec = spec;
  }

  private g(k: string, d = ""): string {
    return this.fields.get(k) ?? d;
  }

  get game(): string {
    return this.spec ? this.spec.name : this.g("game", "?");
  }
  get token(): string {
    return this.g("game", "?");
  }
  get num(): number {
    return parseInt(this.g("num", "0"), 10) || 0;
  }
  get turn(): number {
    return parseInt(this.g("player", "0"), 10) || 0;
  }
  get sender(): string {
    return this.g("sender");
  }
  get id(): string {
    return this.g("id");
  }
  get players(): [string, string] {
    return [this.g("player1"), this.g("player2")];
  }
  get env(): Record<string, string> {
    return Object.fromEntries(this.fields);
  }
  get rawReplay(): string {
    return this.g("replay");
  }
  get state(): any {
    return this.spec?.parse ? this.spec.parse(this.rawReplay, this.env) : null;
  }

  /** Build the URL for the bot's move in response to this one. */
  reply(opts: ReplyOpts): string {
    const f = new Map(this.fields);
    if (this.spec?.turnReply) this.spec.turnReply(f, opts.botId);
    else env.applyTurnRule(f, opts.botId);
    if (opts.env) for (const [k, v] of Object.entries(opts.env)) f.set(k, v);
    if (opts.replay !== undefined) {
      f.set("replay", opts.replay);
    } else if (opts.state !== undefined) {
      if (!this.spec?.build) throw new Error(`game ${this.game} has no build(); pass replay instead`);
      f.set("replay", this.spec.build(opts.state, Object.fromEntries(f)));
    }
    const url = env.toMoveUrl(f, this.ver);
    return opts.https ? toHttps(url) : url;
  }
}

export function read(url: string): Move {
  const { fields, ver, isInvite } = env.parse(url);
  return new Move(fields, ver, isInvite, byToken(fields.get("game") || ""));
}

/**
 * Convert a `data:?ver=N&data=...` move URL to an https carrier URL. GamePigeon
 * reads ver/data from the query regardless of scheme, so it renders identically;
 * this is what Photon needs. No-op if already https.
 */
export function toHttps(moveUrl: string): string {
  return moveUrl.startsWith("data:?")
    ? "https://gamepigeonapp.com/?" + moveUrl.slice("data:?".length)
    : moveUrl;
}
