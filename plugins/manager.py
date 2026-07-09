import os
import sys
import importlib.util
from app.core.config import config
from app.core.logger import logger

class PluginManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PluginManager, cls).__new__(cls)
            cls._instance.loaded_plugins = {}
        return cls._instance

    def discover_and_load_plugins(self, app_context=None):
        """Scans plugins directory and dynamically loads Python extension scripts."""
        logger.info("Scanning for external plugins...")
        plugin_dir = config.PLUGINS_DIR
        if not plugin_dir.exists():
            return

        # Ensure directory is on the path to make importing easier
        sys_path_added = False
        if str(plugin_dir) not in sys.path:
            sys.path.append(str(plugin_dir))
            sys_path_added = True

        for file_name in os.listdir(plugin_dir):
            if file_name.endswith(".py") and not file_name.startswith("__"):
                plugin_name = file_name[:-3]
                file_path = plugin_dir / file_name

                # Avoid duplicate imports
                if plugin_name in self.loaded_plugins:
                    continue

                try:
                    spec = importlib.util.spec_from_file_location(plugin_name, str(file_path))
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[plugin_name] = module
                        spec.loader.exec_module(module)
                        
                        # Call register hook if exists
                        if hasattr(module, "register_plugin"):
                            module.register_plugin(app_context)
                            logger.info(f"Successfully registered plugin: {plugin_name}")
                        else:
                            logger.warn(f"Plugin found but missing register_plugin() hook: {plugin_name}")
                            
                        self.loaded_plugins[plugin_name] = {
                            "module": module,
                            "path": str(file_path),
                            "name": getattr(module, "PLUGIN_NAME", plugin_name),
                            "version": getattr(module, "PLUGIN_VERSION", "1.0.0"),
                            "description": getattr(module, "PLUGIN_DESCRIPTION", "No description provided.")
                        }
                except Exception as e:
                    logger.error(f"Failed to dynamically import plugin {plugin_name}: {e}")

        if sys_path_added and str(plugin_dir) in sys.path:
            # We can leave it on sys.path or remove. Leaving it is generally fine for sub-imports.
            pass

    def get_plugins_metadata(self) -> list:
        """Returns details about loaded plugins."""
        meta = []
        for name, data in self.loaded_plugins.items():
            meta.append({
                "id": name,
                "name": data["name"],
                "version": data["version"],
                "description": data["description"]
            })
        return meta
