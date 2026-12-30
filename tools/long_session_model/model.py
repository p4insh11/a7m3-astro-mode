"""Deterministic host reducer. All device signals and coordinated steps are synthetic."""

from dataclasses import dataclass
from typing import Optional

from tools.astro_config_model.sd_config import (
    Activity, Card, CardKey, FakeClock, Phase, Preferences, ReadStatus, Session,
    encode,
)
from tools.e26_capture_model.model import Query, Sample, Signal, Stream


BACKENDS = {"lcd", "evf", "playback"}


@dataclass
class Display:
    generation: int = 0
    available: bool = False
    requested: Optional[int] = None
    actual: Optional[int] = None


class Model:
    def __init__(self, max_age_ms: int):
        self.clock = FakeClock()
        self.max_age_ms = max_age_ms
        self.epoch = 0
        self.object_generation = 0
        self.session = None
        self.cards = {}
        self.full = set()
        self.stream = None
        self.idle_check = None
        self.revision = 0
        self.wake_pending = False
        self.restore_status = "unconfirmed"
        self.displays = {name: Display() for name in sorted(BACKENDS)}
        self.display_restored = dict.fromkeys(self.displays)
        self.menu_open = False
        self.last_notice = None
        self.end_advised = False
        self.publications = 0

    def apply(self, ms, epoch, kind, data):
        self.clock.advance(ms - self.clock.milliseconds)
        if epoch != self.epoch:
            return "stale_session"
        if kind == "card":
            return self._card(**data)
        if kind in ("enable", "cold", "notice", "restored"):
            return getattr(self, "_" + kind)(**data)
        if self.session is None or not self.session.active:
            return "stock"
        if kind == "wake":
            return self._wake()
        if kind == "exit":
            return self._exit()
        if self.session.asleep:
            return "asleep"
        if kind == "revalidate":
            return self._revalidate(**data)
        if kind == "sleep":
            return self._sleep()
        if self.wake_pending:
            return "wake_pending"

        handlers = {
            "select": self._select, "read": self._read, "menu": self._menu,
            "draft": self._draft, "cancel": self._cancel, "confirm": self._confirm,
            "resolve": self._resolve, "replace": self._replace, "retry": self._retry,
            "capture_source": self._capture_source, "sample": self._sample,
            "step": self._step, "save_ack": self._save_ack,
            "display_backend": self._display_backend, "display_ack": self._display_ack,
        }
        return handlers[kind](**data)

    def _enable(self, slot):
        if self.session is not None and self.session.active:
            return "already_active"
        self._validate_slot(slot)
        self.epoch += 1
        self.session = Session(self.clock, self.cards, slot)
        self.menu_open = False
        self.wake_pending = False
        self.restore_status = "unconfirmed"
        self.display_restored = dict.fromkeys(self.displays)
        self.revision = 0
        self._reset_observations()
        return "enabled"

    @staticmethod
    def _validate_slot(slot):
        if type(slot) is not int or slot not in (1, 2):
            raise ValueError("slot must be 1 or 2")

    def _reset_observations(self):
        self.stream = None
        self.idle_check = None
        for display in self.displays.values():
            display.generation += 1
            display.available = False
            display.requested = None
            display.actual = None

    def _cold(self):
        if self.session is not None and self.session.active:
            self._exit()
        self.epoch += 1
        self.session = None
        self.wake_pending = False
        self.restore_status = "unconfirmed"
        self.display_restored = dict.fromkeys(self.displays)
        self.last_notice = None
        self.end_advised = False
        return "stock_boot"

    def _exit(self):
        self.session.exit()
        self.menu_open = False
        self._reset_observations()
        return "exited"

    def _restored(self, observed, backend=None):
        if self.session is None or self.session.active:
            return "no_exit_to_observe"
        if type(observed) is not bool:
            return "unconfirmed"
        if backend is not None:
            if backend not in self.displays:
                raise ValueError("invalid display backend")
            if self.display_restored[backend] is not False:
                self.display_restored[backend] = observed
            return "confirmed" if self.display_restored[backend] else "failed"
        if self.restore_status != "failed":
            self.restore_status = "confirmed" if observed else "failed"
        return self.restore_status

    def _sleep(self):
        tx = self.session.transaction
        if tx is not None and tx.published:
            self.session._fail("sleep after publication")
        self.session.sleep()
        self._cancel()
        self._reset_observations()
        return "asleep"

    def _wake(self):
        if not self.session.asleep:
            return "already_awake"
        self.session.asleep = False
        self.wake_pending = True
        return "wake_pending"

    def _revalidate(self, session_ok, backends_ok, slot, volume, mount):
        if not self.wake_pending:
            return "no_wake_to_revalidate"
        session = self.session
        self._check_binding()
        card = self.cards.get(session.slot)
        key = CardKey(slot, volume, mount) if volume else None
        if session_ok is not True or backends_ok is not True:
            return "wake_pending"
        if session.frozen or card is None or not card.ready or key is None or key != card.key:
            # With identity unavailable, require explicit reselection before any write.
            self._freeze_binding()
        self.wake_pending = False
        return "awake"

    def _freeze_binding(self):
        session = self.session
        session.frozen = True
        session.due = None
        session._fail("binding lost")
        self.idle_check = None

    def _check_binding(self):
        session = self.session
        if session.binding is not None and not session.frozen and session._bound_card() is None:
            self._freeze_binding()

    def _card(self, slot, volume=None, mount=0, ready=True, writable=True,
              full=False, supported=True, read_error=False, formal=None, replace=False):
        self._validate_slot(slot)
        key = CardKey(slot, volume, mount) if volume else None
        previous = self.cards.get(slot)
        if previous is not None and key is not None and previous.key == key and not replace:
            card = previous
            if formal is not None:
                card.formal = bytes.fromhex(formal)
        else:
            card = Card(key, None if formal is None else bytes.fromhex(formal))
        card.ready = ready
        card.writable = writable
        card.publish_supported = supported
        card.read_error = read_error
        self.cards[slot] = card
        if full:
            self.full.add(slot)
        else:
            self.full.discard(slot)
        session = self.session
        if session is not None and session.active:
            if replace and session.binding is not None and slot == session.slot:
                self._freeze_binding()
            self._check_binding()
        return "card_observed"

    def _select(self, slot):
        self._validate_slot(slot)
        session = self.session
        tx = session.transaction
        if tx is not None and tx.published:
            return "published_pending"
        self.idle_check = None
        self._cancel()
        # Preserve local edits across reselection so load can surface conflicts.
        if not session.edited:
            session.select(slot)
        else:
            current = session.current
            session.select(slot)
            session.current = current
            session.edited = True
            session.conflict = session.read_status != ReadStatus.INCOMPLETE
        return "selected"

    def _read(self):
        self._check_binding()
        if self.session.frozen:
            return "binding_frozen"
        self.session.load()
        return self.session.read_status.name.lower()

    def _menu(self):
        if not self.menu_open:
            self.menu_open = True
            self.session.draft = self.session.current
        return "menu"

    def _draft(self, values):
        if not self.menu_open:
            return "menu_closed"
        preferences = Preferences(*values)
        encode(preferences)
        self.session.draft = preferences
        return "draft"

    def _cancel(self):
        self.menu_open = False
        self.session.close_menu()
        return "cancelled"

    def _confirm(self):
        session = self.session
        if not self.menu_open:
            return "menu_closed"
        previous = session.current
        session.confirm(session.draft)
        self.menu_open = False
        if previous == session.current and all(
                display.requested is not None for display in self.displays.values()):
            return "unchanged"
        self.revision += 1
        for backend, display in self.displays.items():
            display.requested = 2 * session.current.astro_mode if backend == "lcd" else 0
            display.actual = None
        return "confirmed"

    def _resolve(self, keep_current):
        if not self.session.conflict:
            return "no_conflict"
        self.session.resolve_conflict(keep_current)
        self.session.due = None
        if not keep_current:
            self.session.edited = False
            self.revision += 1
            for display in self.displays.values():
                display.requested = None
                display.actual = None
        return "resolved"

    def _replace(self):
        self.session.authorize_replacement()
        if (not self.session.replacement_required
                and self.session.due == self.clock.milliseconds + 1500):
            return "scheduled"
        return "blocked"

    def _retry(self):
        if not self.session.edited or self.session.conflict:
            return "blocked"
        return "scheduled" if self.session.retry() else "blocked"

    def _capture_source(self, generation):
        if generation <= self.object_generation:
            return "stale_source"
        self.object_generation = generation
        self.stream = Stream(self.epoch, generation, self.max_age_ms)
        self.idle_check = None
        return "source_started"

    def _sample(self, generation, seq, shot, query=0, valid=0, active=0,
                capture_raw=0, timer_raw=2, observed_ms=None):
        if self.stream is None or generation != self.stream.generation:
            return "stale_source"
        if self.stream.errors:
            return "unknown"
        ms = self.clock.milliseconds if observed_ms is None else observed_ms
        if not 0 <= ms <= self.clock.milliseconds:
            self.stream.errors = ("invalid_timestamp",)
            return "unknown"
        self.stream.ingest(Sample(self.epoch, generation, seq, ms, shot, Query(query),
                                  capture_raw, timer_raw, Signal(valid), Signal(active)))
        return self.activity

    @property
    def activity(self):
        if self.stream is None:
            return "unknown"
        result = self.stream.classify(self.clock.milliseconds)
        if result.active:
            return "busy"
        return "idle" if result.idle else "unknown"

    def _step(self, coordinated=False, fault=None):
        session = self.session
        self._read()
        if self.activity != "idle" or coordinated is not True:
            self.idle_check = None
            return "gate_" + (self.activity if self.activity != "idle" else "uncoordinated")

        card = session._bound_card()
        if card is not None and card.read_error:
            self.idle_check = None
            if session.transaction is not None and session.transaction.published:
                session._fail("card read failed after publication")
                return "unknown_commit"
            return "gate_card_read"

        tx = session.transaction
        phase = None if tx is None else tx.phase
        if phase == Phase.PUBLISH:
            check = self.idle_check
            if check is None or not self.stream.recheck_idle(
                    check, tx.request.number, self.clock.milliseconds):
                # Refresh only when the previous candidate was invalidated, not
                # when a second observation simply has not arrived yet.
                sample = self.stream.latest
                if (check is None or sample.seq > check.seq
                        or check.revision != tx.request.number):
                    self.idle_check = self.stream.remember_idle(
                        tx.request.number, self.clock.milliseconds)
                return "publish_recheck"

        if fault is None and phase == Phase.WRITE and session.slot in self.full:
            fault = "card full"
        session.activity = Activity.IDLE
        session.step(fault)
        tx = session.transaction
        if phase != Phase.PUBLISH and tx is not None and tx.phase == Phase.PUBLISH:
            self.idle_check = self.stream.remember_idle(tx.request.number, self.clock.milliseconds)
        if phase == Phase.PUBLISH:
            self.idle_check = None
            if tx is not None and tx.published:
                self.publications += 1
                return "published"
        if session.failure:
            return "unknown_commit" if session.commit_unknown else "failed"
        if tx is not None:
            return tx.phase.name.lower()
        return "waiting" if session.due is not None else "no_work"

    def _save_ack(self, number, slot, volume, mount):
        tx = self.session.transaction
        if tx is None or tx.request.number != number:
            return "stale_save_ack"
        if tx.request.binding != CardKey(slot, volume, mount):
            return "stale_save_ack"
        card = self.session._bound_card()
        if tx.phase == Phase.ACK and card is not None and (
                card.read_error or card.formal != tx.request.record):
            self.session._fail("formal changed before acknowledgement")
            return "unknown_commit"
        return "saved" if self.session.acknowledge(tx.request) else "stale_save_ack"

    def _display_backend(self, backend, generation, available):
        display = self.displays[backend]
        if generation <= display.generation:
            return "stale_backend"
        display.generation = generation
        display.available = available is True
        display.actual = None
        return "backend_observed"

    def _display_ack(self, backend, generation, revision, mode, observed):
        display = self.displays[backend]
        if (not display.available or generation != display.generation
                or revision != self.revision or display.requested is None
                or mode != display.requested):
            return "stale_display_ack"
        display.actual = mode if observed is True else None
        return "display_confirmed" if display.actual is not None else "display_unconfirmed"

    def _notice(self, power, ambient_c, warning=None, remaining_minutes=None):
        self.last_notice = (power, ambient_c, warning, remaining_minutes)
        self.end_advised |= warning in ("low_battery", "heat")
        return "notice_recorded"

    @property
    def save_status(self):
        session = self.session
        if session is None:
            return "stock"
        if session.commit_unknown or (session.transaction and session.transaction.published):
            return "unknown"
        if session.failure:
            return "failed"
        if self.wake_pending or session.asleep:
            return "unconfirmed"
        if session.conflict:
            return "conflict"
        if session.transaction or session.due is not None:
            return "pending"
        card = session._bound_card()
        if session.current_is_saved and card is not None:
            if card.read_error or card.formal != session.expected_formal:
                return "unconfirmed"
            return "saved"
        return "unsaved"

    def snapshot(self):
        return {
            "activity": self.activity,
            "publications": self.publications,
            "save": self.save_status,
            "restoration": self.restore_status,
            "active": self.session is not None and self.session.active,
            "display": {name: state.actual for name, state in self.displays.items()},
            "display_restored": dict(self.display_restored),
            "end_advised": self.end_advised,
        }
