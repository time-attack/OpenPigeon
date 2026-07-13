"""GamePigeon's iMessage extension identity.

Every GamePigeon game rides one Messages app-extension balloon; providers need
these to render the bubble on the recipient's device. Values are from the
public app bundle (GamePigeon 2.2.6).
"""

TEAM_ID = "EWFNLB79LQ"
BUNDLE_ID = "com.gamerdelights.gamepigeon.ext"
APP_STORE_ID = 1124197642
APP_NAME = "GamePigeon"

# The full balloon plugin identifier iMessage uses under the hood.
BALLOON_PLUGIN_ID = (
    "com.apple.messages.MSMessageExtensionBalloonPlugin:"
    + TEAM_ID + ":" + BUNDLE_ID
)
