/**
 * Blooio provider — send GamePigeon balloons over the Blooio v4 REST API and
 * parse the `message.received` webhook. Uses the global `fetch` (Node 18+).
 *
 *   const bloo = new Blooio({ apiKey: "api_...", fromNumber: "+1..." });
 *   await bloo.send(url, { to: "+1..." });
 *
 *   const inbound = Blooio.fromWebhook(req.body);
 *   if (inbound) await bloo.send(inbound.move.reply({ botId, state }), {
 *     to: inbound.replyTo!,
 *   });
 *
 * Blooio delivers inbound app balloons already decoded: the webhook's
 * `data.imessage_app.url` is the app-state URL your bot reads, so you don't have
 * to decode anything Apple-specific yourself. Balloons render natively on the
 * recipient's own GamePigeon extension. A Blooio iMessage number is self-serve,
 * so the send path below works as soon as you have an API key.
 */

import { APP_NAME, BUNDLE_ID, TEAM_ID } from "../identity.ts";
import { Inbound, looksLikeGamePigeon } from "../inbound.ts";
import { read } from "../move.ts";

const BASE = "https://api.blooio.com/v4";

/**
 * The `imessage_app` content carrying a GamePigeon balloon (Blooio v4 shape).
 * Blooio is transport-only: it forwards the app-state `url` under your app's
 * identity and the recipient's GamePigeon draws the board — no image attached.
 */
export function appPart(url: string, caption = "GamePigeon"): Record<string, unknown> {
  return {
    bundle_id: BUNDLE_ID,
    team_id: TEAM_ID,
    url,
    app_name: APP_NAME,
    caption,
  };
}

export interface SendOpts {
  to?: string;
  caption?: string;
  /** Override the sending channel for this message (defaults to `fromNumber`). */
  from?: string;
}

export class Blooio {
  private apiKey: string;
  private fromNumber: string;
  constructor(opts: { apiKey: string; fromNumber: string }) {
    if (!opts?.apiKey) throw new Error("Blooio: `apiKey` is required");
    if (!opts?.fromNumber) throw new Error("Blooio: `fromNumber` is required");
    this.apiKey = opts.apiKey;
    this.fromNumber = opts.fromNumber;
  }

  private async post(channel: string, body: unknown): Promise<any> {
    const res = await fetch(`${BASE}/channels/${encodeURIComponent(channel)}/messages`, {
      method: "POST",
      headers: { Authorization: `Bearer ${this.apiKey}`, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const text = await res.text();
    if (!res.ok) throw new Error(`Blooio ${res.status}: ${text}`);
    return text ? JSON.parse(text) : {};
  }

  /** Send any GamePigeon URL (invite or move) as a balloon. */
  async send(url: string, opts: SendOpts = {}): Promise<any> {
    if (!opts.to) throw new Error("Blooio.send: `to` is required");
    return this.post(opts.from ?? this.fromNumber, {
      to: opts.to,
      imessage_app: appPart(url, opts.caption ?? "GamePigeon"),
    });
  }

  /** Send a plain text message (e.g. an agent's chat reply). */
  async sendText(text: string, opts: SendOpts = {}): Promise<any> {
    if (!opts.to) throw new Error("Blooio.sendText: `to` is required");
    return this.post(opts.from ?? this.fromNumber, { to: opts.to, text });
  }

  /**
   * Parse a Blooio webhook body into an Inbound, or null if not a GamePigeon
   * move. Blooio delivers the balloon already decoded, so `data.imessage_app.url`
   * carries the app-state URL (event `message.received`, `message_type`
   * "imessage_app"); `data.sender` is the reply target and `data.chat_id` the
   * conversation.
   */
  static fromWebhook(body: any): Inbound | null {
    if (!body || typeof body !== "object") return null;
    const type = String(body.type ?? body.event_type ?? "");
    if (type && !type.includes("received")) return null; // inbound messages only
    const data = body.data ?? body;
    // Only decode a genuine app balloon — never a plain text message that merely
    // quotes a GamePigeon URL. Blooio labels balloons `message_type:
    // "imessage_app"` and puts the decoded app-state URL on `data.imessage_app.url`,
    // so read that field directly instead of scanning the whole payload.
    if (data.message_type && data.message_type !== "imessage_app") return null;
    const app = data.imessage_app;
    const url =
      app && typeof app === "object" && typeof app.url === "string" ? app.url : null;
    if (!url || !looksLikeGamePigeon(url)) return null;
    const sender = data.sender ?? {};
    const replyTo =
      (typeof sender === "object" ? sender.identifier ?? sender.handle : sender) ??
      data.contact?.identifier ??
      null;
    const chatId = data.chat_id ?? null;
    return new Inbound(read(url), replyTo, chatId, url, "blooio");
  }
}
