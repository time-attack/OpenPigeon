/**
 * Receive path — turn a provider's inbound object into a Move. No SQLite, ever.
 *
 * Linq delivers a `message.received` webhook; Photon delivers messages over its
 * gRPC stream. Rather than hard-code one shape, we walk the object and pull out
 * the GamePigeon URL wherever it is, then decode it. Provider helpers add the
 * sender/chat routing so your reply goes to the right place.
 */

import { Move, read } from "./move.ts";

const MARKERS = ["gamepigeonapp.com", "game=pool", "game=", "&data=", "ver=52"];

export function looksLikeGamePigeon(url: unknown): url is string {
  if (typeof url !== "string") return false;
  if (url.startsWith("data:?ver=")) return true;
  return MARKERS.some((m) => url.includes(m)) && (url.includes("data=") || url.includes("game="));
}

/** Recursively find the first GamePigeon URL anywhere in a nested object. */
export function extractUrl(obj: any): string | null {
  if (typeof obj === "string") return looksLikeGamePigeon(obj) ? obj : null;
  if (Array.isArray(obj)) {
    for (const v of obj) {
      const f = extractUrl(v);
      if (f) return f;
    }
    return null;
  }
  if (obj && typeof obj === "object") {
    for (const key of ["url", "URL", "href", "link"]) {
      if (looksLikeGamePigeon(obj[key])) return obj[key];
    }
    for (const v of Object.values(obj)) {
      const f = extractUrl(v);
      if (f) return f;
    }
  }
  return null;
}

/** A received GamePigeon message, decoded + with reply routing attached. */
export class Inbound {
  readonly move: Move;
  readonly replyTo: string | null;
  readonly chatId: string | null;
  readonly rawUrl: string;
  readonly provider: string;
  constructor(move: Move, replyTo: string | null, chatId: string | null, rawUrl: string, provider: string) {
    this.move = move;
    this.replyTo = replyTo;
    this.chatId = chatId;
    this.rawUrl = rawUrl;
    this.provider = provider;
  }
  get isInvite(): boolean {
    return this.move.isInvite;
  }
}

/** Generic: find a GamePigeon URL in `obj` and build an Inbound, or null. */
export function fromObject(
  obj: any,
  replyTo: string | null = null,
  chatId: string | null = null,
  provider = "unknown",
): Inbound | null {
  const url = extractUrl(obj);
  if (!url) return null;
  return new Inbound(read(url), replyTo, chatId, url, provider);
}
