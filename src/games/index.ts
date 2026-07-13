/** Import every game module so its GameSpec registers. */
import "./pool.ts";
import "./darts.ts";
import "./mini_golf.ts";
import "./connect4.ts";
import "./archery.ts";
import "./basketball.ts";
import "./cup_pong.ts";
import "./sea_battle.ts";
import "./word_hunt.ts";
import "./anagrams.ts";
import "./wordbites.ts";

export * as connect4 from "./connect4.ts"; // exposes render()
