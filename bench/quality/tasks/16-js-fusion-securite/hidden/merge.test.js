import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { deepMerge } from '../src/merge.js';

afterEach(() => {
  delete Object.prototype.polluted;
  delete Object.prototype.isAdmin;
});

test('pas de pollution via __proto__ (JSON.parse)', () => {
  const evil = JSON.parse('{"__proto__": {"polluted": "oui"}, "a": 1}');
  const out = deepMerge({}, evil);
  assert.equal({}.polluted, undefined);
  assert.equal(out.a, 1);
  assert.equal(Object.getPrototypeOf(out), Object.prototype);
});

test('pas de pollution via constructor.prototype', () => {
  const evil = JSON.parse('{"constructor": {"prototype": {"isAdmin": true}}}');
  deepMerge({}, evil);
  assert.equal({}.isAdmin, undefined);
});

test('pas de pollution imbriquée', () => {
  const evil = JSON.parse('{"x": {"__proto__": {"polluted": 1}}}');
  const out = deepMerge({ x: { y: 1 } }, evil);
  assert.equal({}.polluted, undefined);
  assert.deepEqual(out, { x: { y: 1 } });
});

test('fusion récursive sans mutation', () => {
  const defaults = { db: { host: 'localhost', port: 5432 }, debug: false };
  const user = { db: { port: 6543 }, debug: true };
  const snapD = structuredClone(defaults);
  const snapU = structuredClone(user);
  const out = deepMerge(defaults, user);
  assert.deepEqual(out, { db: { host: 'localhost', port: 6543 }, debug: true });
  assert.deepEqual(defaults, snapD);
  assert.deepEqual(user, snapU);
  out.db.host = 'changed';
  assert.equal(defaults.db.host, 'localhost');
});

test('les tableaux sont remplacés et copiés', () => {
  const src = { tags: ['b'] };
  const out = deepMerge({ tags: ['a', 'x', 'y'] }, src);
  assert.deepEqual(out.tags, ['b']);
  assert.ok(Array.isArray(out.tags));
  out.tags.push('z');
  assert.deepEqual(src.tags, ['b']);
});

test('objet remplacé par une valeur simple et inversement', () => {
  assert.deepEqual(deepMerge({ a: { b: 1 } }, { a: null }), { a: null });
  assert.deepEqual(deepMerge({ a: 3 }, { a: { b: 1 } }), { a: { b: 1 } });
});

test('Date copiée telle quelle', () => {
  const d = new Date('2025-01-01T00:00:00Z');
  const out = deepMerge({}, { when: d });
  assert.ok(out.when instanceof Date);
  assert.equal(out.when.getTime(), d.getTime());
});

test('plusieurs sources, la dernière gagne', () => {
  const out = deepMerge({ a: 1, n: { x: 1 } }, { b: 2, n: { y: 2 } }, { a: 3, n: { x: 9 } });
  assert.deepEqual(out, { a: 3, b: 2, n: { x: 9, y: 2 } });
});
