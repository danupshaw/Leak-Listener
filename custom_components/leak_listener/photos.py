"""Private location photos, stored locally and fetched over authenticated HA WebSocket."""
import base64
import binascii
import time
from homeassistant.helpers.storage import Store

MAX_BYTES = 600_000
MAX_PHOTOS = 150

def validate_jpeg(value):
    if not isinstance(value, str) or len(value) > ((MAX_BYTES + 2) // 3) * 4:
        raise ValueError("Photo too large; choose a smaller image")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Invalid photo data") from exc
    if len(raw) > MAX_BYTES or not raw.startswith(b"\xff\xd8\xff") or not raw.endswith(b"\xff\xd9"):
        raise ValueError("Only a valid JPEG is accepted")
    return value

class Photos:
    def __init__(self, hass):
        self.store = Store(hass, 1, "leak_listener_photos", private=True)
        self.items = {}

    async def load(self):
        items = await self.store.async_load()
        if isinstance(items, dict):
            self.items = items

    def version(self, key):
        return self.items.get(key, {}).get("updated")

    def get(self, key):
        return self.items.get(key)

    async def save(self, key, jpeg):
        jpeg = validate_jpeg(jpeg)
        if key not in self.items and len(self.items) >= MAX_PHOTOS:
            raise ValueError("Photo library is full")
        candidate = dict(self.items)
        candidate[key] = {"jpeg": jpeg, "updated": time.time()}
        await self.store.async_save(candidate)
        self.items = candidate

    async def remove(self, key):
        candidate = dict(self.items)
        candidate.pop(key, None)
        await self.store.async_save(candidate)
        self.items = candidate
