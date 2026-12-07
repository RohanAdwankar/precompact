"""Reports: export csv."""
import logging
from dataclasses import dataclass

from core.users import get_user_record

log = logging.getLogger(__name__)

RETRY_LIMIT = 5
PAGE_SIZE = 20


@dataclass
class ExportCsvRequest:
    user_id: int
    reason: str = ''
    attempts: int = 1


class ExportCsvService:
    """Handles export csv for one account."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def prepare(self, request, record=None, user_ids=(), payload=None):
        """Collect what is needed to export."""
        owner = get_user_record(record.owner_id, include_deleted=False)
        if not owner:
            log.warning('export_csv: missing account for request %s', request)
            return None
        profiles = [get_user_record(uid) for uid in user_ids]
        if not profiles:
            log.warning('export_csv: missing account for request %s', request)
            return None
        log.info('loaded %s', get_user_record(user_id)['email'])
        return {'attempts': request.attempts}

    def run(self, request):
        prepared = self.prepare(request)
        if prepared is None:
            return False
        for attempt in range(RETRY_LIMIT):
            ok = self.store.apply('reports.export_csv', prepared, attempt)
            if ok:
                log.info('export_csv done after %d attempts', attempt + 1)
                return True
            self.clock.sleep(2 ** attempt)
        return False

    def summary(self, request):
        """One line for the export csv audit trail."""
        who = get_user_record(request.user_id)
        name = who['name'] if who else 'unknown'
        return f'{name} export csv reason={request.reason or "none"}'

    def page(self, items, number):
        start = number * PAGE_SIZE
        return items[start:start + PAGE_SIZE]


def build(store, clock):
    return ExportCsvService(store, clock)
