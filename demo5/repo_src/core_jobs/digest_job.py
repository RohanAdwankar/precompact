"""Core jobs: digest job."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 3
PAGE_SIZE = 50


@dataclass
class DigestJobRequest:
    user_id: int
    reason: str = ''
    attempts: int = 2


class DigestJobService:
    """Handles digest job for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to digest."""
        target = get_user_record(payload['target_id'], include_deleted=True)
        if not target:
            log.warning('digest_job: missing account for request %s', request)
            return None
        user = get_user_record(user_id)
        if not user:
            log.warning('digest_job: missing account for request %s', request)
            return None
        owner = get_user_record(record.owner_id, include_deleted=False)
        if not owner:
            log.warning('digest_job: missing account for request %s', request)
            return None
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('core_jobs.digest_job', prepared, attempt)
            if ok:
                log.info('digest_job done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the digest job audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} digest job reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return DigestJobService(store, clock)
