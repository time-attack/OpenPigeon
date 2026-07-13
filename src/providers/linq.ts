/**
 * Linq provider — send GamePigeon balloons over the Linq REST API and parse the
 * `message.received` webhook. Uses the global `fetch` (Node 18+).
 *
 *   const linq = new Linq({ token: "linq_...", fromNumber: "+1..." });
 *   await linq.send(url, { to: "+1..." });
 *
 *   const inbound = Linq.fromWebhook(req.body);
 *   if (inbound) await linq.send(inbound.move.reply({ botId, state }), {
 *     to: inbound.replyTo!, chatId: inbound.chatId ?? undefined,
 *   });
 */

import { APP_NAME, APP_STORE_ID, BUNDLE_ID, TEAM_ID } from "../identity.ts";
import { extractUrl, Inbound } from "../inbound.ts";
import { read } from "../move.ts";

const BASE = "https://api.linqapp.com/api/partner/v3";

/** The `imessage_app` message part carrying a GamePigeon balloon.
 *  App identity is nested under `app`; caption goes under `layout` (per the
 *  Linq partner API). No image is attached — over Linq the recipient's
 *  GamePigeon extension renders the board natively (liveLayoutInfo). */
export function appPart(url: string, caption = "GamePigeon"): Record<string, unknown> {
  return {
    type: "imessage_app",
    app: { name: APP_NAME, team_id: TEAM_ID, bundle_id: BUNDLE_ID, app_store_id: APP_STORE_ID },
    url,
    fallback_text: caption,
    layout: { caption },
  };
}

export interface SendOpts {
  to?: string;
  caption?: string;
  chatId?: string;
}

export class Linq {
  private token: string;
  private fromNumber?: string;
  constructor(opts: { token: string; fromNumber?: string }) {
    this.token = opts.token;
    this.fromNumber = opts.fromNumber;
  }

  private async post(path: string, body: unknown): Promise<any> {
    const res = await fetch(BASE + path, {
      method: "POST",
      headers: { Authorization: `Bearer ${this.token}`, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const text = await res.text();
    if (!res.ok) throw new Error(`Linq ${res.status}: ${text}`);
    return text ? JSON.parse(text) : {};
  }

  /** List the account's Linq phone numbers (the `from` line lives here). */
  async phoneNumbers(): Promise<any> {
    const res = await fetch(BASE + "/phone_numbers", {
      headers: { Authorization: `Bearer ${this.token}` },
    });
    const text = await res.text();
    if (!res.ok) throw new Error(`Linq ${res.status}: ${text}`);
    return text ? JSON.parse(text) : {};
  }

  /** Send any GamePigeon URL (invite or move) as a balloon. */
  async send(url: string, opts: SendOpts = {}): Promise<any> {
    return this.sendPart(appPart(url, opts.caption ?? "GamePigeon"), opts);
  }

  /** Send a plain text message (e.g. an agent's chat reply). */
  async sendText(text: string, opts: SendOpts = {}): Promise<any> {
    return this.sendPart({ type: "text", value: text }, opts);
  }

  private async sendPart(part: Record<string, unknown>, opts: SendOpts): Promise<any> {
    const message = { parts: [part] };
    if (opts.chatId) return this.post(`/chats/${opts.chatId}/messages`, { message });
    const body: Record<string, unknown> = { to: [opts.to], message };
    if (this.fromNumber) body.from = this.fromNumber;
    return this.post("/chats", body);
  }

  /**
   * Parse a Linq webhook body into an Inbound, or null if not a GamePigeon move.
   * Handles `message.received` (v3, 2026-02-03): data.parts[] carry the URL,
   * data.sender_handle.handle is the reply target, data.chat.id the conversation.
   */
  static fromWebhook(body: any): Inbound | null {
    if (!body || typeof body !== "object") return null;
    const et = String(body.event_type ?? "");
    if (et && !et.includes("received")) return null; // only inbound message events
    const data = body.data ?? body;
    const url = extractUrl(data);
    if (!url) return null;
    const sender = data.sender_handle ?? {};
    const replyTo =
      (typeof sender === "object" ? sender.handle : sender) ?? data.from ?? data.sender ?? null;
    const chat = data.chat ?? {};
    const chatId = (typeof chat === "object" ? chat.id : chat) ?? null;
    return new Inbound(read(url), replyTo, chatId, url, "linq");
  }
}
