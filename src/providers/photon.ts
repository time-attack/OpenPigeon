/**
 * Photon provider — one process, no bridge. Photon holds a gRPC stream via
 * spectrum-ts; you read messages from `app.messages` and send with
 * `space.send(customizedMiniApp(...))`, all in Node.
 *
 *   for await (const [space, message] of app.messages) {
 *     const inbound = Photon.fromMessage(message);
 *     if (!inbound || inbound.isInvite) continue;
 *     const url = inbound.move.reply({ botId, state: inbound.move.state, https: true });
 *     await space.send(customizedMiniApp(Photon.balloon(url)));
 *   }
 *
 * GamePigeon needs an https carrier on Photon (it drops custom schemes), so build
 * move replies with `reply({ https: true })`.
 */

import { APP_NAME, APP_STORE_ID, BUNDLE_ID, TEAM_ID } from "../identity.ts";
import { extractUrl, Inbound } from "../inbound.ts";
import { read } from "../move.ts";

export interface BalloonSpec {
  appName: string;
  teamId: string;
  extensionBundleId: string;
  appStoreId: number;
  url: string;
  layout: { caption: string; imageTitle?: string; image?: string };
}

export class Photon {
  /** Args for spectrum-ts `customizedMiniApp(...)`. Pass the result straight in. */
  static balloon(url: string, caption = "Your move!", imagePath?: string): BalloonSpec {
    const layout: BalloonSpec["layout"] = { caption, imageTitle: caption };
    if (imagePath) layout.image = imagePath;
    return {
      appName: APP_NAME,
      teamId: TEAM_ID,
      extensionBundleId: BUNDLE_ID,
      appStoreId: APP_STORE_ID,
      url,
      layout,
    };
  }

  /**
   * Parse a spectrum-ts Message into an Inbound, or null. App balloons arrive as
   * `content.type === "richlink"` with `content.url`; falls back to a deep scan.
   */
  static fromMessage(message: any): Inbound | null {
    if (!message || typeof message !== "object") return null;
    let url: string | null = null;
    const content = message.content;
    if (content && content.type === "richlink" && typeof content.url === "string") {
      url = content.url;
    }
    if (!url) url = extractUrl(message);
    if (!url) return null;
    const sender = message.sender ?? {};
    const replyTo = (typeof sender === "object" ? sender.handle ?? sender.id : sender) ?? null;
    const space = message.space ?? {};
    const chatId = (typeof space === "object" ? space.id : space) ?? null;
    return new Inbound(read(url), replyTo, chatId, url, "photon");
  }
}
