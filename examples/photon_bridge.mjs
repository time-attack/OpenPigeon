// Photon bridge — the Node half of a GamePigeon bot on Photon.
//
// Photon isn't webhook-based: spectrum-ts holds a gRPC message stream. This
// bridge reads incoming messages, forwards each to your Python service (which
// uses openpigeon.from_photon(...) to decode and compute the reply URL), then
// sends the reply back through spectrum-ts.
//
//   npm i spectrum-ts
//   PHOTON_PROJECT_ID=... PHOTON_PROJECT_SECRET=... PY_URL=http://127.0.0.1:8000/photon node examples/photon_bridge.mjs
//
// Your Python endpoint (PY_URL) receives the raw message JSON and returns
// {"reply_url": "...", "caption": "..."} or {} to skip. Build reply_url with
// Move.reply(..., https=True) so it rides the https carrier Photon needs.

import { Spectrum } from "spectrum-ts";
import { imessage, customizedMiniApp } from "spectrum-ts/providers/imessage";

const PY_URL = process.env.PY_URL;
const app = await Spectrum({
  projectId: process.env.PHOTON_PROJECT_ID,
  projectSecret: process.env.PHOTON_PROJECT_SECRET,
  providers: [imessage.config()],
});
const im = imessage(app);
const myId = /* your account id */ process.env.PHOTON_ACCOUNT_ID;

for await (const [space, message] of app.messages) {
  if (message.sender?.id === myId) continue;                 // skip our own
  // hand the whole message to Python for decode + move logic
  const res = await fetch(PY_URL, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(message),
  }).then((r) => r.json());
  if (!res.reply_url) continue;

  // openpigeon.Photon.balloon(reply_url) gives exactly these args
  await space.send(
    customizedMiniApp({
      appName: "GamePigeon",
      teamId: "EWFNLB79LQ",
      extensionBundleId: "com.gamerdelights.gamepigeon.ext",
      appStoreId: 1124197642,
      url: res.reply_url,
      layout: { caption: res.caption || "Your move!" },
    })
  );
}
