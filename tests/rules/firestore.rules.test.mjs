import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { after, before, beforeEach, describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  assertFails,
  assertSucceeds,
  initializeTestEnvironment,
} from '@firebase/rules-unit-testing';
import {
  addDoc,
  collection,
  deleteDoc,
  doc,
  getDoc,
  getDocs,
  orderBy,
  query,
  setDoc,
  Timestamp,
  updateDoc,
  where,
} from 'firebase/firestore';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const rules = readFileSync(resolve(root, 'firestore.rules'), 'utf8');
const emulatorHost = process.env.FIRESTORE_EMULATOR_HOST || '127.0.0.1:8080';
const separatorIndex = emulatorHost.lastIndexOf(':');
const host = emulatorHost.slice(0, separatorIndex);
const port = Number(emulatorHost.slice(separatorIndex + 1));

const UID_A = 'seed-test-cuenta-a';
const UID_B = 'seed-test-cuenta-b';
const UID_C = 'seed-test-cuenta-c';

let testEnv;

async function seedFixtures() {
  await testEnv.withSecurityRulesDisabled(async (context) => {
    const db = context.firestore();
    await setDoc(doc(db, 'users', UID_A), { display_name: 'Cuenta A', is_synthetic: true });
    await setDoc(doc(db, 'users', UID_B), { display_name: 'Cuenta B', is_synthetic: true });
    await setDoc(doc(db, 'users', UID_C), { display_name: 'Cuenta C', is_synthetic: true });

    await setDoc(doc(db, 'diagnostics', 'diag-a-activo'), {
      user_id: UID_A,
      plant_name: 'Tomate',
      disease_name: 'Saludable',
      confidence: 0.92,
      estado: 'ACTIVO',
      created_at: Timestamp.fromDate(new Date('2026-12-01T10:00:00Z')),
      updated_at: Timestamp.fromDate(new Date('2026-12-01T10:00:00Z')),
      schema_version: 1,
      is_synthetic: true,
      dataset_id: 'avance1-v1',
    });

    await setDoc(doc(db, 'diagnostics', 'diag-a-baja'), {
      user_id: UID_A,
      plant_name: 'Papa',
      disease_name: 'Tizón tardío',
      confidence: 0.85,
      estado: 'BAJA',
      created_at: Timestamp.fromDate(new Date('2026-12-01T09:00:00Z')),
      updated_at: Timestamp.fromDate(new Date('2026-12-01T09:30:00Z')),
      schema_version: 1,
      is_synthetic: true,
      dataset_id: 'avance1-v1',
    });

    await setDoc(doc(db, 'diagnostics', 'diag-b-activo'), {
      user_id: UID_B,
      plant_name: 'Manzana',
      disease_name: 'Sarna del manzano',
      confidence: 0.88,
      estado: 'ACTIVO',
      created_at: Timestamp.fromDate(new Date('2026-12-01T11:00:00Z')),
      updated_at: Timestamp.fromDate(new Date('2026-12-01T11:00:00Z')),
      schema_version: 1,
      is_synthetic: true,
      dataset_id: 'avance1-v1',
    });

    await setDoc(doc(db, 'diagnostics', 'diag-a-activo', 'chats', 'msg-a-1'), {
      role: 'user',
      content: '¿Qué cuidados necesita el tomate?',
      created_at: Timestamp.fromDate(new Date('2026-12-01T10:05:00Z')),
    });

    await setDoc(doc(db, 'diagnostics', 'diag-b-activo', 'chats', 'msg-b-1'), {
      role: 'user',
      content: 'Consulta privada de B',
      created_at: Timestamp.fromDate(new Date('2026-12-01T11:05:00Z')),
    });

    await setDoc(doc(db, 'j2_connection_probes', 'probe-1'), {
      is_synthetic: true,
      probe: 'J2',
    });

    await setDoc(doc(db, 'rutas_desconocidas', 'doc-1'), {
      campo: 'restringido',
    });
  });
}

describe('Firestore Security Rules (D4)', () => {
  before(async () => {
    testEnv = await initializeTestEnvironment({
      projectId: 'demo-symptoleaf-g3',
      firestore: { host, port, rules },
    });
  });

  beforeEach(async () => {
    await testEnv.clearFirestore();
    await seedFixtures();
  });

  after(async () => {
    if (testEnv) {
      await testEnv.clearFirestore();
      await testEnv.cleanup();
    }
  });

  it('permite leer el perfil propio y deniega perfiles ajenos, listados y no autenticados', async () => {
    const dbA = testEnv.authenticatedContext(UID_A).firestore();
    const dbB = testEnv.authenticatedContext(UID_B).firestore();
    const dbAnon = testEnv.unauthenticatedContext().firestore();

    const own = await assertSucceeds(getDoc(doc(dbA, 'users', UID_A)));
    assert.equal(own.exists(), true);

    await assertFails(getDoc(doc(dbA, 'users', UID_B)));
    await assertFails(getDoc(doc(dbB, 'users', UID_C)));
    await assertFails(getDocs(collection(dbA, 'users')));
    await assertFails(getDoc(doc(dbAnon, 'users', UID_A)));
  });

  it('permite leer y consultar diagnósticos propios, incluso dados de baja o historial vacío', async () => {
    const dbA = testEnv.authenticatedContext(UID_A).firestore();
    const dbC = testEnv.authenticatedContext(UID_C).firestore();

    const activeDoc = await assertSucceeds(getDoc(doc(dbA, 'diagnostics', 'diag-a-activo')));
    const inactiveDoc = await assertSucceeds(getDoc(doc(dbA, 'diagnostics', 'diag-a-baja')));
    assert.equal(activeDoc.data().user_id, UID_A);
    assert.equal(inactiveDoc.data().estado, 'BAJA');

    const ownActiveQuery = query(
      collection(dbA, 'diagnostics'),
      where('user_id', '==', UID_A),
      where('estado', '==', 'ACTIVO'),
      orderBy('created_at', 'desc'),
    );
    const activeResults = await assertSucceeds(getDocs(ownActiveQuery));
    assert.deepEqual(
      activeResults.docs.map((item) => item.id),
      ['diag-a-activo'],
    );

    const ownAllQuery = query(
      collection(dbA, 'diagnostics'),
      where('user_id', '==', UID_A),
      orderBy('created_at', 'desc'),
    );
    const allResults = await assertSucceeds(getDocs(ownAllQuery));
    assert.deepEqual(
      allResults.docs.map((item) => item.id),
      ['diag-a-activo', 'diag-a-baja'],
    );

    const emptyResults = await assertSucceeds(
      getDocs(query(collection(dbC, 'diagnostics'), where('user_id', '==', UID_C))),
    );
    assert.equal(emptyResults.size, 0);
  });

  it('deniega lecturas y consultas de diagnósticos ajenos, inexistentes o sin autenticación', async () => {
    const dbA = testEnv.authenticatedContext(UID_A).firestore();
    const dbAnon = testEnv.unauthenticatedContext().firestore();

    await assertFails(getDoc(doc(dbA, 'diagnostics', 'diag-b-activo')));
    await assertFails(getDoc(doc(dbA, 'diagnostics', 'no-existe')));
    await assertFails(getDocs(collection(dbA, 'diagnostics')));
    await assertFails(
      getDocs(query(collection(dbA, 'diagnostics'), where('user_id', '==', UID_B))),
    );

    await assertFails(getDoc(doc(dbAnon, 'diagnostics', 'diag-a-activo')));
    await assertFails(
      getDocs(query(collection(dbAnon, 'diagnostics'), where('user_id', '==', UID_A))),
    );
  });

  it('permite leer chats solo al propietario del diagnóstico padre', async () => {
    const dbA = testEnv.authenticatedContext(UID_A).firestore();
    const dbB = testEnv.authenticatedContext(UID_B).firestore();
    const dbC = testEnv.authenticatedContext(UID_C).firestore();
    const dbAnon = testEnv.unauthenticatedContext().firestore();

    const ownChat = await assertSucceeds(
      getDoc(doc(dbA, 'diagnostics', 'diag-a-activo', 'chats', 'msg-a-1')),
    );
    assert.equal(ownChat.exists(), true);

    const ownChats = await assertSucceeds(
      getDocs(collection(dbA, 'diagnostics', 'diag-a-activo', 'chats')),
    );
    assert.equal(ownChats.size, 1);

    await assertFails(getDoc(doc(dbB, 'diagnostics', 'diag-a-activo', 'chats', 'msg-a-1')));
    await assertFails(getDocs(collection(dbB, 'diagnostics', 'diag-a-activo', 'chats')));
    await assertFails(getDocs(collection(dbC, 'diagnostics', 'diag-a-activo', 'chats')));
    await assertFails(getDoc(doc(dbA, 'diagnostics', 'diag-b-activo', 'chats', 'msg-b-1')));
    await assertFails(getDoc(doc(dbA, 'diagnostics', 'inexistente', 'chats', 'msg-1')));
    await assertFails(getDoc(doc(dbAnon, 'diagnostics', 'diag-a-activo', 'chats', 'msg-a-1')));
  });

  it('deniega toda escritura directa desde el SDK cliente y cualquier ruta desconocida', async () => {
    const dbA = testEnv.authenticatedContext(UID_A).firestore();
    const dbB = testEnv.authenticatedContext(UID_B).firestore();
    const dbAnon = testEnv.unauthenticatedContext().firestore();

    await assertFails(setDoc(doc(dbA, 'users', UID_A), { display_name: 'Editado' }));
    await assertFails(updateDoc(doc(dbA, 'users', UID_A), { display_name: 'Editado' }));
    await assertFails(deleteDoc(doc(dbA, 'users', UID_A)));
    await assertFails(setDoc(doc(dbAnon, 'users', 'nuevo'), { display_name: 'Anon' }));

    await assertFails(
      setDoc(doc(dbA, 'diagnostics', 'nuevo-diag'), {
        user_id: UID_A,
        plant_name: 'Tomate',
        disease_name: 'Saludable',
        confidence: 0.9,
      }),
    );
    await assertFails(
      addDoc(collection(dbA, 'diagnostics'), {
        user_id: UID_A,
        plant_name: 'Tomate',
        disease_name: 'Saludable',
        confidence: 0.9,
      }),
    );
    await assertFails(updateDoc(doc(dbA, 'diagnostics', 'diag-a-activo'), { estado: 'BAJA' }));
    await assertFails(deleteDoc(doc(dbA, 'diagnostics', 'diag-a-activo')));
    await assertFails(updateDoc(doc(dbB, 'diagnostics', 'diag-a-activo'), { plant_name: 'Papa' }));
    await assertFails(deleteDoc(doc(dbAnon, 'diagnostics', 'diag-a-activo')));

    await assertFails(
      setDoc(doc(dbA, 'diagnostics', 'diag-a-activo', 'chats', 'msg-nuevo'), {
        role: 'user',
        content: 'Escritura directa bloqueada',
      }),
    );
    await assertFails(
      deleteDoc(doc(dbA, 'diagnostics', 'diag-a-activo', 'chats', 'msg-a-1')),
    );

    await assertFails(getDoc(doc(dbA, 'j2_connection_probes', 'probe-1')));
    await assertFails(getDoc(doc(dbA, 'rutas_desconocidas', 'doc-1')));
    await assertFails(setDoc(doc(dbA, 'rutas_desconocidas', 'doc-2'), { x: 1 }));
    await assertFails(getDoc(doc(dbAnon, 'rutas_desconocidas', 'doc-1')));
  });
});
