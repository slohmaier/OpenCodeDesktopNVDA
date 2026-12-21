import appModuleHandler
import globalPluginHandler
from logHandler import log

EXECUTABLE = "opencode-desktop"
APP_MODULE = "runeOpenCodeAppModule"


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		appModuleHandler.registerExecutableWithAppModule(EXECUTABLE, APP_MODULE)
		log.info("RuneOpenCodeDesktopAccess: executable alias registered")

	def terminate(self, *args, **kwargs):
		appModuleHandler.unregisterExecutable(EXECUTABLE)
		log.info("RuneOpenCodeDesktopAccess: executable alias unregistered")
		super().terminate(*args, **kwargs)
