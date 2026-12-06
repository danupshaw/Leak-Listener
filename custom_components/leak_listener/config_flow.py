"""GUI setup for Leak Listener."""
from homeassistant import config_entries
from homeassistant.helpers import selector, device_registry as dr
from homeassistant.util import slugify
import voluptuous as vol

DOMAIN = "leak_listener"
CHANNELS = ("phone", "tablet", "text", "voice")
DEFAULTS = {key: [] for key in CHANNELS}
DEFAULTS.update({"lights": [], "flash_enabled": False})

def service_labels(hass):
    """Prefer actual device/entity names and fall back to readable service names."""
    names = {}
    for device in dr.async_get(hass).devices.values():
        for name in (device.name_by_user, device.name):
            if name:
                names.setdefault(slugify(name), device.name_by_user or device.name)
    for domain in ("media_player", "notify"):
        for state in hass.states.async_all(domain):
            names.setdefault(slugify(state.name), state.name)
            names.setdefault(state.entity_id.split(".", 1)[1], state.name)
    return names

def friendly_service(service, names):
    for prefix in ("mobile_app_", "alexa_media_"):
        if service.startswith(prefix):
            suffix = service[len(prefix):]
            break
    else:
        suffix = service
    label = names.get(suffix) or suffix.replace("_", " ").title()
    for old, new in (("Iphone","iPhone"),("Ipad","iPad"),("Imac","iMac"),("Macbook","MacBook")):
        label = label.replace(old, new)
    return label

def schema(hass, values):
    available = sorted(hass.services.async_services().get("notify", {}))
    mobile = [s for s in available if s.startswith("mobile_app_")]
    voice = [s for s in available if s.startswith("alexa_media_") and s != "alexa_media_last_called"]
    text = [s for s in available if not s.startswith(("mobile_app_", "alexa_media_")) and s not in ("send_message", "persistent_notification", "notify")]
    fields = {}
    names = service_labels(hass)
    for key, candidates in (("phone", mobile), ("tablet", mobile), ("text", text), ("voice", voice)):
        previous = values.get(key, [])
        choices = sorted(set(candidates) | set(previous))
        fields[vol.Optional(key, default=previous)] = selector.SelectSelector(selector.SelectSelectorConfig(
            options=[{"value": choice, "label": friendly_service(choice, names)} for choice in choices],
            multiple=True, mode=selector.SelectSelectorMode.DROPDOWN))
    fields[vol.Optional("lights", default=values.get("lights", []))] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="light", multiple=True))
    fields[vol.Optional("flash_enabled", default=values.get("flash_enabled", False))] = selector.BooleanSelector()
    return vol.Schema(fields)

class LeakListenerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(title="Leak Listener", data=user_input)
        return self.async_show_form(step_id="user", data_schema=schema(self.hass, DEFAULTS))

    @staticmethod
    def async_get_options_flow(config_entry):
        return LeakListenerOptionsFlow()

class LeakListenerOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        values = {**DEFAULTS, **self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=schema(self.hass, values))
