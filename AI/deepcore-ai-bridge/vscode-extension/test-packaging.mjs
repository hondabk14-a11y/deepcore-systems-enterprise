import assert from 'node:assert/strict';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = dirname(fileURLToPath(import.meta.url));
const cli = join(root, 'node_modules', '@vscode', 'vsce', 'vsce');

function withFixture(run) {
  const fixture = mkdtempSync(join(dirname(root), '.packaging-test-'));
  try {
    for (const name of ['package.json', 'README.md', 'extension.js', '.vscodeignore']) {
      copyFileSync(join(root, name), join(fixture, name));
    }
    const put = (name) => {
      const path = join(fixture, name);
      mkdirSync(dirname(path), { recursive: true });
      // Empty fixtures contain no credentials or private material.
      writeFileSync(path, '');
    };
    const list = () => {
      const result = spawnSync(process.execPath, [cli, 'ls', '--no-dependencies'], {
        cwd: fixture, encoding: 'utf8', timeout: 30_000,
      });
      assert.equal(result.status, 0, result.stderr);
      return new Set(result.stdout.trim().split(/\r?\n/));
    };
    run({ fixture, put, list });
  } finally {
    rmSync(fixture, { recursive: true, force: true });
  }
}

test('VSCE excludes sensitive and development files at every nesting level', () => {
  withFixture(({ put, list }) => {
    const excluded = [
      '.env', '.env.example', 'nested/.env.production',
      'fixture.pem', 'fixture.key', 'nested/fixture.p12', 'nested/fixture.pfx', 'nested/fixture.jks',
      'secrets/note.txt', 'nested/credentials/note.txt', 'nested/wallets/note.txt',
      '.vscode/tasks.json', 'package-lock.json', 'test-packaging.mjs',
    ];
    excluded.forEach(put);
    put('assets/public.txt');
    const files = list();
    for (const name of excluded) assert(!files.has(name), `${name} must not be packaged`);
    for (const name of ['package.json', 'README.md', 'extension.js', 'assets/public.txt']) {
      assert(files.has(name), `${name} must be packaged`);
    }
  });
});

test('VSCE keeps ignore negation and dot-file matching with the patched matcher', () => {
  withFixture(({ fixture, put, list }) => {
    const ignore = join(fixture, '.vscodeignore');
    writeFileSync(ignore, `${readFileSync(ignore, 'utf8')}\nfixtures/**\n!fixtures/public.txt\n`);
    put('fixtures/public.txt');
    put('fixtures/private.txt');
    put('fixtures/.hidden.txt');
    const files = list();
    assert(files.has('fixtures/public.txt'));
    assert(!files.has('fixtures/private.txt'));
    assert(!files.has('fixtures/.hidden.txt'));
  });
});
