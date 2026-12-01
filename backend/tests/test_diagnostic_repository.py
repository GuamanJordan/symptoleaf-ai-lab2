import hmac
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from threading import Barrier, Event
from uuid import uuid4

import pytest
from firebase_admin import firestore
from google.api_core.exceptions import AlreadyExists

from app.config.firebase import firebase_runtime
from app.config.settings import Settings
from app.domain.diagnostic import Diagnostic, DiagnosticStatus
from app.repository.diagnostics import InvalidDiagnosticCursor
from app.repository.firestore_diagnostic import FirestoreDiagnosticRepository

pytestmark = pytest.mark.emulator
INITIAL_TIME = datetime(2026, 12, 1, 12, 0, 0, 345678, tzinfo=UTC)
TEST_SIGNING_KEY = b"test" * 8


@pytest.fixture
def store():
    settings = Settings(_env_file=None, app_env="test")
    with firebase_runtime(settings) as firebase_app:
        database = firestore.client(app=firebase_app)
        collection = database.collection("diagnostics")
        repo = FirestoreDiagnosticRepository(firebase_app, cursor_signing_key=TEST_SIGNING_KEY)
        owner_uid = f"owner-{uuid4().hex}"
        ids = []

        def make_diagnostic(**fields):
            diagnostic = replace(
                Diagnostic(
                    id=str(uuid4()),
                    user_id=owner_uid,
                    plant_name="Tomate",
                    disease_name="Saludable",
                    confidence=0.9,
                    created_at=INITIAL_TIME,
                    updated_at=INITIAL_TIME,
                    dataset_id="avance1-v1",
                ),
                **fields,
            )
            ids.append(diagnostic.id)
            return diagnostic

        try:
            yield repo, collection, owner_uid, make_diagnostic
        finally:
            try:
                batch = database.batch()
                for id in ids:
                    batch.delete(collection.document(id))
                if ids:
                    batch.commit()
            finally:
                database.close()


def test_create_get_and_do_not_overwrite(store):
    repo, collection, owner, make = store
    diagnostic = make(
        image_url="https://example.com/hoja.png",
        treatment="Texto sintético",
    )
    assert repo.create(diagnostic) == diagnostic
    raw = collection.document(diagnostic.id).get().to_dict()
    assert "id" not in raw
    assert raw["user_id"] == owner
    assert raw["estado"] == "ACTIVO"
    assert raw["is_synthetic"] is True
    assert raw["created_at"] == INITIAL_TIME
    assert repo.get_owned(diagnostic.id, owner) == diagnostic
    assert repo.get_owned(diagnostic.id, "otra-cuenta") is None
    assert repo.get_owned(str(uuid4()), owner) is None

    with pytest.raises(AlreadyExists):
        repo.create(replace(diagnostic, plant_name="Papa"))
    assert repo.get_owned(diagnostic.id, owner) == diagnostic


def test_paginates_same_timestamp_and_filters_by_owner_and_status(store):
    repo, _, owner, make = store
    active_a = make()
    active_b = make()
    inactive = make(estado=DiagnosticStatus.INACTIVE)
    older = make(created_at=INITIAL_TIME - timedelta(days=1))
    foreign = make(user_id="otra-cuenta")
    for record in (active_a, active_b, inactive, older, foreign):
        repo.create(record)

    first = repo.list_owned(owner, limit=2)
    assert first.next_cursor is not None
    second = repo.list_owned(owner, limit=2, cursor=first.next_cursor)
    expected = sorted((active_a, active_b, inactive), key=lambda row: row.id, reverse=True)
    assert first.items + second.items == (*expected, older)
    assert second.next_cursor is None

    active = repo.list_owned(owner, DiagnosticStatus.ACTIVE)
    assert active.items == (*[row for row in expected if row != inactive], older)
    assert repo.list_owned(owner, DiagnosticStatus.INACTIVE).items == (inactive,)
    assert repo.list_owned("cuenta-vacia").items == ()


def test_rejects_a_cursor_from_a_different_query_or_owner(store):
    repo, _, owner, make = store
    for _ in range(2):
        repo.create(make())
    page = repo.list_owned(owner, DiagnosticStatus.ACTIVE, limit=1)
    assert page.next_cursor is not None

    with pytest.raises(InvalidDiagnosticCursor, match="no corresponde"):
        repo.list_owned(owner, DiagnosticStatus.INACTIVE, cursor=page.next_cursor)
    with pytest.raises(InvalidDiagnosticCursor, match="no corresponde"):
        repo.list_owned("otra-cuenta", DiagnosticStatus.ACTIVE, cursor=page.next_cursor)
    with pytest.raises(InvalidDiagnosticCursor, match="no es válido"):
        repo.list_owned(owner, cursor="???")


def test_rejects_modified_cursor_for_same_user_and_filter(store):
    repo, _, owner, make = store
    records = [repo.create(make()), repo.create(make())]
    page = repo.list_owned(owner, DiagnosticStatus.ACTIVE, limit=1)
    assert page.next_cursor is not None
    _, signature = page.next_cursor.split(".")
    different_id = next(record.id for record in records if record.id != page.items[0].id)
    modified_cursor = f"{different_id}.{signature}"

    with pytest.raises(InvalidDiagnosticCursor, match="no corresponde"):
        repo.list_owned(owner, DiagnosticStatus.ACTIVE, cursor=modified_cursor)


def test_rejects_signed_invalid_uuid_before_fetching_cursor_document(store, monkeypatch):
    repo, _, owner, _ = store
    invalid_id = "g0000000-0000-4000-8000-000000000001"
    scope = json.dumps((owner, None, invalid_id), separators=(",", ":")).encode()
    signature = hmac.digest(TEST_SIGNING_KEY, scope, "sha256").hex()

    def unexpected_lookup(_id):
        pytest.fail("Un cursor con UUID inválido no debe buscar su documento")

    monkeypatch.setattr(repo, "_document", unexpected_lookup)
    with pytest.raises(InvalidDiagnosticCursor, match="UUID"):
        repo.list_owned(owner, cursor=f"{invalid_id}.{signature}")


def test_default_page_size_and_limit_bounds(store):
    repo, _, owner, make = store
    for _ in range(101):
        repo.create(make())

    assert len(repo.list_owned(owner).items) == 50
    page = repo.list_owned(owner, limit=100)
    assert len(page.items) == 100
    assert page.next_cursor is not None
    assert len(repo.list_owned(owner, limit=100, cursor=page.next_cursor).items) == 1
    for invalid_limit in (0, 101, True):
        with pytest.raises(ValueError, match="entre 1 y 100"):
            repo.list_owned(owner, limit=invalid_limit)


def test_transaction_updates_only_mutable_fields_and_keeps_cursor_after_a_baja(store):
    repo, _, owner, make = store
    current = repo.create(make())
    older = repo.create(make(created_at=INITIAL_TIME - timedelta(days=1)))
    page = repo.list_owned(owner, DiagnosticStatus.ACTIVE, limit=1)
    assert page.items == (current,)
    assert page.next_cursor is not None
    next_time = INITIAL_TIME + timedelta(minutes=1)

    def modify(transaction):
        previous = repo.get_owned(current.id, owner, transaction)
        assert previous == current
        assert repo.get_owned(current.id, "otra-cuenta", transaction) is None
        repo.save(
            replace(
                previous,
                plant_name="Papa",
                updated_at=next_time,
                estado=DiagnosticStatus.INACTIVE,
                created_at=next_time,
                schema_version=10,
                is_synthetic=False,
                dataset_id=None,
            ),
            transaction,
        )
        return "guardado"

    assert repo.run_transaction(modify) == "guardado"
    assert repo.get_owned(current.id, owner) == replace(
        current, plant_name="Papa", updated_at=next_time, estado=DiagnosticStatus.INACTIVE
    )
    next_active_page = repo.list_owned(owner, DiagnosticStatus.ACTIVE, cursor=page.next_cursor)
    assert next_active_page.items == (older,)


def test_transaction_does_not_commit_on_exception(store):
    repo, _, owner, make = store
    original = repo.create(make())

    def abort(transaction):
        stored = repo.get_owned(original.id, owner, transaction)
        assert stored is not None
        repo.save(replace(stored, plant_name="Papa"), transaction)
        raise RuntimeError("abortar la transacción")

    with pytest.raises(RuntimeError, match="abortar"):
        repo.run_transaction(abort)
    assert repo.get_owned(original.id, owner) == original


def test_concurrent_transactions_observe_only_one_active_to_baja_transition(store):
    repo, _, owner, make = store
    original = repo.create(make())
    first_read = Event()
    second_started = Event()
    first_committed = Event()

    def transition(*, first: bool):
        def apply(transaction):
            if not first:
                second_started.set()
                # Las dos transacciones se solapan. Evitar que ambas mantengan
                # un bloqueo de lectura mientras la primera intenta escribir.
                assert first_committed.wait(timeout=15)
            stored = repo.get_owned(original.id, owner, transaction)
            assert stored is not None
            if stored.estado is DiagnosticStatus.INACTIVE:
                return False
            if first:
                first_read.set()
                assert second_started.wait(timeout=15)
            repo.save(replace(stored, estado=DiagnosticStatus.INACTIVE), transaction)
            return True

        changed = repo.run_transaction(apply)
        if first:
            first_committed.set()
        return changed

    with ThreadPoolExecutor(max_workers=2) as executor:
        winner = executor.submit(transition, first=True)
        assert first_read.wait(timeout=15)
        observer = executor.submit(transition, first=False)
        assert winner.result() is True
        assert observer.result() is False
    assert repo.get_owned(original.id, owner).estado is DiagnosticStatus.INACTIVE


def test_competing_transactions_retry_and_only_one_applies_baja(store):
    repo, _, owner, make = store
    original = repo.create(make())
    both_read_active = Barrier(2, timeout=20)

    def transition():
        first_read = True
        observed = []

        def apply(transaction):
            nonlocal first_read
            stored = repo.get_owned(original.id, owner, transaction)
            assert stored is not None
            observed.append(stored.estado)
            if first_read:
                first_read = False
                assert stored.estado is DiagnosticStatus.ACTIVE
                both_read_active.wait()
            if stored.estado is DiagnosticStatus.INACTIVE:
                return False
            repo.save(replace(stored, estado=DiagnosticStatus.INACTIVE), transaction)
            return True

        return repo.run_transaction(apply), observed

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(transition) for _ in range(2)]
        results = dict(future.result(timeout=180) for future in futures)

    assert set(results) == {False, True}
    assert results[False][0] is DiagnosticStatus.ACTIVE
    assert results[False][-1] is DiagnosticStatus.INACTIVE
    assert repo.get_owned(original.id, owner).estado is DiagnosticStatus.INACTIVE
