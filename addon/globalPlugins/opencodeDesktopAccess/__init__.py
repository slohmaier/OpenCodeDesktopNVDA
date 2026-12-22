import appModuleHandler
import core
import globalPluginHandler
import psutil
from logHandler import log

EXECUTABLE = "opencode-desktop"
APP_MODULE = "opencodeDesktopAccessAppModule"
APP_MODULE_FULL = f"appModules.{APP_MODULE}"


def _hasStaleOpenCodeAppModule():
	table = getattr(appModuleHandler, "runningTable", None)
	if not table:
		return False
	for appModule in list(table.values()):
		if getattr(appModule, "appName", None) != EXECUTABLE:
			continue
		if type(appModule).__module__ != APP_MODULE_FULL:
			return True
	return False


def _findOpenCodeProcessIDs():
	pids = []
	try:
		for process in psutil.process_iter(attrs=("pid", "name")):
			name = (process.info.get("name") or "").lower()
			if name in (EXECUTABLE, f"{EXECUTABLE}.exe"):
				pids.append(process.info["pid"])
	except Exception:
		log.debugWarning("OpenCodeDesktopNVDA: process scan failed", exc_info=True)
	return pids


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		appModuleHandler.registerExecutableWithAppModule(EXECUTABLE, APP_MODULE)
		log.info("OpenCodeDesktopNVDA: executable alias registered")
		core.callLater(250, self._ensureAppModuleLoaded)

	def _ensureAppModuleLoaded(self):
		try:
			if _hasStaleOpenCodeAppModule():
				log.info("OpenCodeDesktopNVDA: refreshing stale app module")
				appModuleHandler.reloadAppModules()
				return
			table = getattr(appModuleHandler, "runningTable", {})
			for processID in _findOpenCodeProcessIDs():
				existing = table.get(processID)
				if existing is not None and type(existing).__module__ == APP_MODULE_FULL:
					continue
				log.info("OpenCodeDesktopNVDA: attaching app module to running process %s", processID)
				appModuleHandler.getAppModuleFromProcessID(processID)
		except Exception:
			log.exception("OpenCodeDesktopNVDA: app module startup refresh failed")

	def terminate(self, *args, **kwargs):
		appModuleHandler.unregisterExecutable(EXECUTABLE)
		log.info("OpenCodeDesktopNVDA: executable alias unregistered")
		super().terminate(*args, **kwargs)
