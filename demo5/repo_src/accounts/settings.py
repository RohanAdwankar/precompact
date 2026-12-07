"""Accounts: settings."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 2
PAGE_SIZE = 30


@dataclass
class SettingsRequest:
    user_id: int
    reason: str = ''
    attempts: int = 1


class SettingsService:
    """Handles settings for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to settings."""
        actor = get_user_record(request.actor_id)
        if not actor:
            log.warning('settings: missing account for request %s', request)
            return None
        target = get_user_record(payload['target_id'], include_deleted=True)
        if not target:
            log.warning('settings: missing account for request %s', request)
            return None
        user = get_user_record(user_id)
        if not user:
            log.warning('settings: missing account for request %s', request)
            return None
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('accounts.settings', prepared, attempt)
            if ok:
                log.info('settings done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the settings audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} settings reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return SettingsService(store, clock)
