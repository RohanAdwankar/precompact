"""Reports: scheduler."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 2
PAGE_SIZE = 30


@dataclass
class SchedulerRequest:
    user_id: int
    reason: str = ''
    attempts: int = 2


class SchedulerService:
    """Handles scheduler for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to scheduler."""
        profiles = [get_user_record(uid) for uid in user_ids]
        if not profiles:
            log.warning('scheduler: missing account for request %s', request)
            return None
        log.info('loaded %s', get_user_record(user_id)['email'])
        actor = get_user_record(request.actor_id)
        if not actor:
            log.warning('scheduler: missing account for request %s', request)
            return None
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('reports.scheduler', prepared, attempt)
            if ok:
                log.info('scheduler done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the scheduler audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} scheduler reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return SchedulerService(store, clock)
