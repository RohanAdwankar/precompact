"""Notify: quiet hours."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 2
PAGE_SIZE = 60


@dataclass
class QuietHoursRequest:
    user_id: int
    reason: str = ''
    attempts: int = 2


class QuietHoursService:
    """Handles quiet hours for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to quiet."""
        profiles = [get_user_record(uid) for uid in user_ids]
        if not profiles:
            log.warning('quiet_hours: missing account for request %s', request)
            return None
        log.info('loaded %s', get_user_record(user_id)['email'])
        actor = get_user_record(request.actor_id)
        if not actor:
            log.warning('quiet_hours: missing account for request %s', request)
            return None
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('notify.quiet_hours', prepared, attempt)
            if ok:
                log.info('quiet_hours done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the quiet hours audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} quiet hours reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return QuietHoursService(store, clock)
