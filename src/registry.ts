/**
 * Game registry — every GamePigeon game is one small GameSpec plugged in here.
 *
 * All games share the balloon identity, the cipher, and the state envelope
 * (`sender, player1/2, game, id, player, num, replay, ...`). A game differs only
 * in its `game=` token(s), its `replay`/envelope layout, and a few invite params.
 *
 * `parse`/`build` are OPTIONAL: without them you still get the full envelope and
 * the raw `replay` string — the game just has no friendly typed `state`.
 */

export type Fields = Map<string, string>;

export interface GameSpec {
  name: string;
  tokens: string[];
  doc?: string;
  players?: number;
  /** replay + envelope -> friendly, JSON-serializable state */
  parse?: (replay: string, env: Record<string, string>) => any;
  /** state + envelope -> replay string (inverse of parse) */
  build?: (state: any, env: Record<string, string>) => string;
  /** extra invite query params merged on top of the shared defaults */
  inviteParams?: Record<string, string>;
  /** optional override of the turn transition applied to the envelope on reply */
  turnReply?: (fields: Fields, botId: string) => void;
}

const BY_TOKEN = new Map<string, GameSpec>();
const BY_NAME = new Map<string, GameSpec>();

export function register(spec: GameSpec): GameSpec {
  BY_NAME.set(spec.name, spec);
  for (const t of spec.tokens) BY_TOKEN.set(t, spec);
  return spec;
}

export const byToken = (token: string): GameSpec | undefined => BY_TOKEN.get(token);
export const byName = (name: string): GameSpec | undefined =>
  BY_NAME.get(name) ?? BY_TOKEN.get(name);
export const allSpecs = (): GameSpec[] => Array.from(BY_NAME.values());
