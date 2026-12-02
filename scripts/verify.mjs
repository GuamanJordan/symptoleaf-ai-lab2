// Mismo punto de entrada en Windows y Linux. No ejecuta despliegues ni semillas.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const [nodeMajor, nodeMinor] = process.versions.node.split('.').map(Number);
if (nodeMajor !== 24 || nodeMinor < 12) {
  console.error('Usa Node 24 LTS desde 24.12.0, el mínimo de las dependencias de Firebase.');
  process.exit(1);
}
const python = join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
if (!existsSync(python)) {
  console.error('Falta .venv. Ejecuta python -m venv .venv e instala backend/requirements-dev.txt.');
  process.exit(1);
}
const env = { ...process.env, APP_ENV: 'test', FIREBASE_PROJECT_ID: 'demo-symptoleaf-g3',
  GOOGLE_CLOUD_PROJECT: 'demo-symptoleaf-g3', FIRESTORE_EMULATOR_HOST: '127.0.0.1:8080',
  FIREBASE_AUTH_EMULATOR_HOST: '127.0.0.1:9099', FIRESTORE_DATABASE_ID: '(default)' };
delete env.GOOGLE_APPLICATION_CREDENTIALS;
delete env.GCLOUD_PROJECT;
delete env.CURSOR_SIGNING_KEY;

function run(command, args) {
  const result = spawnSync(command, args, { cwd: root, env, stdio: 'inherit' });
  if (result.error) console.error(result.error.message);
  if (result.error || result.status !== 0) process.exit(result.status || 1);
}
run(python, ['-m', 'pip', 'check']);
run(python, ['-m', 'ruff', 'check', 'backend']);
run(python, ['-m', 'pytest', '-c', 'backend/pyproject.toml', 'backend/tests', '-m', 'not emulator']);
if (!process.argv.includes('--unit')) {
  const firebase = join(root, 'node_modules/firebase-tools/lib/bin/firebase.js');
  const tests = `"${python}" -m pytest -c backend/pyproject.toml backend/tests -m emulator && "${process.execPath}" --test tests/rules/firestore.rules.test.mjs`;
  run(process.execPath, [firebase, 'emulators:exec', '--only', 'auth,firestore',
    '--project', 'demo-symptoleaf-g3', tests]);
}
