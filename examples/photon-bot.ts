// End-to-end GamePigeon bot over Photon — one process, no bridge.
// Photon holds a gRPC message stream via spectrum-ts, so receive AND send live
// here in Node.
//
//   npm i spectrum-ts openpigeon
//   PHOTON_PROJECT_ID=... PHOTON_PROJECT_SECRET=... node examples/photon-bot.ts

import { Spectrum } from "spectrum-ts";
import { imessage, customizedMiniApp } from "spectrum-ts/providers/imessage";
import * as op from "openpigeon";

const BOT_ID = "00000000-0000-4000-8000-OPENPIGEONBOT";

const app = await Spectrum({
  projectId: process.env.PHOTON_PROJECT_ID!,
  projectSecret: process.env.PHOTON_PROJECT_SECRET!,
  providers: [imessage.config()],
});
const myId = process.env.PHOTON_ACCOUNT_ID;

for await (const [space, message] of app.messages) {
  if ((message as any).sender?.id === myId) continue;     // skip our own

  const inbound = op.fromPhotonMessage(message);
  if (!inbound || inbound.isInvite) continue;             // only reply to moves

  const m = inbound.move;
  console.log(`${m.game} move #${m.num} from ${inbound.replyTo}`);

  // build the reply on an https carrier (Photon needs it) and send the balloon
  const url = m.reply({ botId: BOT_ID, state: m.state, https: true });
  await space.send(customizedMiniApp(op.Photon.balloon(url, "Your move!")));
}
