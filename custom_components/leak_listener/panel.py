"""Serve and register the bundled dashboard without YAML or resource installation."""
from pathlib import Path
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig

PATH = "leak-listener"
STATIC = "/leak_listener_static_121"
MARKER = "leak_listener_static_registered"

async def register(hass):
    if not hass.data.get(MARKER):
        await hass.http.async_register_static_paths([
            StaticPathConfig(STATIC + "/leak-listener.js", str(Path(__file__).parent / "leak-listener.js"), False),
            StaticPathConfig(STATIC + "/icon.png", str(Path(__file__).parent / "brand" / "icon.png"), False)
        ])
        hass.data[MARKER] = True
    await panel_custom.async_register_panel(
        hass, frontend_url_path=PATH, webcomponent_name="leak-listener-panel",
        sidebar_title="Leak Listener", sidebar_icon="mdi:water-alert",
        module_url=STATIC + "/leak-listener.js", require_admin=False,
        config={}, embed_iframe=False,
    )

def remove(hass):
    frontend.async_remove_panel(hass, PATH)
