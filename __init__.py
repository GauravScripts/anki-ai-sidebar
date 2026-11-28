from aqt import mw

from . import panel, settings

panel.setup()
mw.addonManager.setConfigAction(__name__, settings.open_settings)
