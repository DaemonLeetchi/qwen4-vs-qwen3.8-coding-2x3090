import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, writeFile, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Store } from '../src/store.js';

async function fresh() {
  const dir = await mkdtemp(join(tmpdir(), 'store-'));
  return join(dir, 'data.json');
}

test('set / get / remove en promesses', async () => {
  const s = new Store(await fresh());
  assert.equal(await s.get('a'), undefined);
  await s.set('a', { n: 1 });
  assert.deepEqual(await s.get('a'), { n: 1 });
  assert.equal(await s.remove('a'), true);
  assert.equal(await s.remove('a'), false);
  assert.equal(await s.get('a'), undefined);
});

test('retourne des Promises', async () => {
  const s = new Store(await fresh());
  const p = s.set('k', 1);
  assert.ok(p instanceof Promise);
  await p;
  assert.ok(s.get('k') instanceof Promise);
});

test('50 set concurrents : aucune écriture perdue', async () => {
  const file = await fresh();
  const s = new Store(file);
  await Promise.all(Array.from({ length: 50 }, (_, i) => s.set(`k${i}`, i)));
  const keys = await s.keys();
  assert.equal(keys.length, 50);
  const onDisk = JSON.parse(await readFile(file, 'utf8'));
  for (let i = 0; i < 50; i++) assert.equal(onDisk[`k${i}`], i);
});

test('set et remove entremêlés', async () => {
  const s = new Store(await fresh());
  await Promise.all([s.set('a', 1), s.set('b', 2), s.remove('a'), s.set('c', 3)]);
  assert.deepEqual(await s.keys(), ['b', 'c']);
});

test('keys triées', async () => {
  const s = new Store(await fresh());
  await s.set('z', 1); await s.set('a', 2); await s.set('m', 3);
  assert.deepEqual(await s.keys(), ['a', 'm', 'z']);
});

test('JSON invalide : get rejette', async () => {
  const file = await fresh();
  await writeFile(file, '{ pas du json', 'utf8');
  const s = new Store(file);
  await assert.rejects(() => s.get('a'));
});

test('persistance entre instances', async () => {
  const file = await fresh();
  await new Store(file).set('x', 'y');
  assert.equal(await new Store(file).get('x'), 'y');
});
