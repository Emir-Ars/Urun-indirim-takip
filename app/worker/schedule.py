"""Zamanlanmış canlı işlerin saatleri; worker bu saatlere yakın işe başlamaz.

Tur başlarken tarama kilidi doluysa o tur hiç yapılmaz (çıkış 3) ve akşam kaydı
kaybolur. Bu yüzden worker kilide güvenmekle kalmaz, saatlerden önce de çekilir.
Saatler Görev Zamanlayıcı gibi bilgisayarın yerel saatidir (saat dilimsiz).
"""

from datetime import datetime, time, timedelta

SUNDAY = 6
# scripts/*zamanlayici_kur.ps1 ile aynı olmalı (tests/test_worker.py denetler).
TOURS = (time(10), time(22))
SHADOW = time(11)
DISCOVERY = (SUNDAY, time(14))

# En uzun adım (jobs.DISCOVERY_TIMEOUT) bu pencereye sığar.
QUIET_BEFORE = timedelta(minutes=15)
QUIET_AFTER = timedelta(minutes=5)
STOP_BEFORE = timedelta(minutes=2)
# Bilgisayar kapalıyken kaçan turu Görev Zamanlayıcı açılıştan sonra yapar.
MISSED_TOUR_WAIT = timedelta(minutes=20)


def _starts(now: datetime) -> list[datetime]:
    starts = []
    for offset in range(-1, 3):
        day = now.date() + timedelta(days=offset)
        times = [*TOURS, SHADOW]
        if day.weekday() == DISCOVERY[0]:
            times.append(DISCOVERY[1])
        starts += [datetime.combine(day, at) for at in times]
    return sorted(starts)


def next_start(now: datetime) -> datetime:
    return next(start for start in _starts(now) if start > now)


def quiet_until(now: datetime, before: timedelta = QUIET_BEFORE) -> datetime | None:
    """Zamanlanmış bir işin çevresindeyse yeniden başlanabilecek an."""
    for start in _starts(now):
        if start - before < now < start + QUIET_AFTER:
            return start + QUIET_AFTER
    return None


def last_tour(now: datetime) -> datetime:
    return max(
        start for start in _starts(now) if start <= now and start.time() in TOURS
    )
