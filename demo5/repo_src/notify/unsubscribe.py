"""Notify: unsubscribe."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 5
PAGE_SIZE = 50


@dataclass
class UnsubscribeRequest:
    user_id: int
    reason: str = ''
    attempts: int = 1


class UnsubscribeService:
    """Handles unsubscribe for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to unsubscribe."""
        owner = get_user_record(record.owner_id, include_deleted=False)
        if not owner:
            log.warning('unsubscribe: missing account for request %s', request)
            return None
        profiles = [get_user_record(uid) for uid in user_ids]
        if not profiles:
            log.warning('unsubscribe: missing account for request %s', request)
            return None
        log.info('loaded %s', get_user_record(user_id)['email'])
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('notify.unsubscribe', prepared, attempt)
            if ok:
                log.info('unsubscribe done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the unsubscribe audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} unsubscribe reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return UnsubscribeService(store, clock)
