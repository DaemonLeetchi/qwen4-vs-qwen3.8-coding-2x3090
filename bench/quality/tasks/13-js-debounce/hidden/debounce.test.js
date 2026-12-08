import { test, mock, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { debounce } from '../src/debounce.js';

beforeEach(() => mock.timers.enable({ apis: ['setTimeout'] }));
afterEach(() => mock.timers.reset());

test('trailing : derniers arguments et this conservés', () => {
  const calls = [];
  const obj = { name: 'o', f: debounce(function (...a) { calls.push([this?.name, ...a]); }, 100) };
  obj.f(1); obj.f(2); obj.f(3, 4);
  mock.timers.tick(99);
  assert.equal(calls.length, 0);
  mock.timers.tick(1);
  assert.deepEqual(calls, [['o', 3, 4]]);
});

test('le délai repart à chaque appel', () => {
  const fn = mock.fn();
  const d = debounce(fn, 100);
  d(); mock.timers.tick(60); d(); mock.timers.tick(60);
  assert.equal(fn.mock.callCount(), 0);
  mock.timers.tick(40);
  assert.equal(fn.mock.callCount(), 1);
});

test('leading seul', () => {
  const fn = mock.fn();
  const d = debounce(fn, 100, { leading: true, trailing: false });
  d('a'); d('b'); d('c');
  assert.equal(fn.mock.callCount(), 1);
  assert.deepEqual(fn.mock.calls[0].arguments, ['a']);
  mock.timers.tick(200);
  assert.equal(fn.mock.callCount(), 1);
  d('d');
  assert.equal(fn.mock.callCount(), 2);
});

test('leading + trailing : un seul appel si un seul appel dans la rafale', () => {
  const fn = mock.fn();
  const d = debounce(fn, 100, { leading: true, trailing: true });
  d('x');
  mock.timers.tick(150);
  assert.equal(fn.mock.callCount(), 1);
  d('a'); d('b');
  assert.equal(fn.mock.callCount(), 2);
  mock.timers.tick(100);
  assert.equal(fn.mock.callCount(), 3);
  assert.deepEqual(fn.mock.calls[2].arguments, ['b']);
});

test('cancel annule l\'appel en attente', () => {
  const fn = mock.fn();
  const d = debounce(fn, 100);
  d(1); d.cancel();
  mock.timers.tick(500);
  assert.equal(fn.mock.callCount(), 0);
  d(2); mock.timers.tick(100);
  assert.equal(fn.mock.callCount(), 1);
});

test('flush exécute immédiatement et retourne le résultat', () => {
  const d = debounce((x) => x * 2, 100);
  d(21);
  assert.equal(d.flush(), 42);
  mock.timers.tick(500);
  assert.equal(d.flush(), 42);
});

test('flush sans appel en attente ne rappelle pas fn', () => {
  const fn = mock.fn(() => 'r');
  const d = debounce(fn, 100);
  d.flush();
  assert.equal(fn.mock.callCount(), 0);
  d(); mock.timers.tick(100);
  assert.equal(fn.mock.callCount(), 1);
  d.flush();
  assert.equal(fn.mock.callCount(), 1);
});
