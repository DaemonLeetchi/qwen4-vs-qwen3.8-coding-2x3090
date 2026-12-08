import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Router } from '../src/router.js';

const h = (name) => Object.assign(() => name, { label: name });

test('route statique (régression)', () => {
  const r = new Router().get('/health', h('health'));
  const m = r.match('get', '/health');
  assert.equal(m.handler.label, 'health');
  assert.deepEqual(m.params, {});
  assert.equal(r.match('GET', '/nope'), null);
});

test('paramètres nommés et décodage', () => {
  const r = new Router().get('/users/:id/posts/:postId', h('p'));
  const m = r.match('GET', '/users/42/posts/hello%20world');
  assert.deepEqual(m.params, { id: '42', postId: 'hello world' });
  assert.equal(r.match('GET', '/users/42/posts'), null);
  assert.equal(r.match('GET', '/users//posts/1'), null);
});

test('joker final', () => {
  const r = new Router().get('/files/*', h('f'));
  assert.deepEqual(r.match('GET', '/files/a/b%20c.txt').params, { '*': 'a/b c.txt' });
  assert.equal(r.match('GET', '/other/a'), null);
});

test('query string', () => {
  const r = new Router().get('/search', h('s'));
  const m = r.match('GET', '/search?q=caf%C3%A9&page=2&q=th%C3%A9');
  assert.deepEqual(m.query, { q: 'thé', page: '2' });
  assert.deepEqual(r.match('GET', '/search').query, {});
});

test('slash final ignoré', () => {
  const r = new Router().get('/users/:id', h('u')).get('/', h('root'));
  assert.deepEqual(r.match('GET', '/users/7/').params, { id: '7' });
  assert.equal(r.match('GET', '/').handler.label, 'root');
});

test('statique prioritaire sur paramètre, quel que soit l\'ordre', () => {
  const r = new Router().get('/users/:id', h('byId')).get('/users/me', h('me'));
  assert.equal(r.match('GET', '/users/me').handler.label, 'me');
  assert.equal(r.match('GET', '/users/12').handler.label, 'byId');
});

test('à égalité, ordre de déclaration', () => {
  const r = new Router().get('/a/:x', h('first')).get('/a/:y', h('second'));
  assert.equal(r.match('GET', '/a/1').handler.label, 'first');
});

test('405 avec méthodes autorisées triées', () => {
  const r = new Router().post('/items/:id', h('p')).delete('/items/:id', h('d')).get('/items', h('l'));
  assert.deepEqual(r.match('PUT', '/items/3'), { error: 405, allow: ['DELETE', 'POST'] });
  assert.equal(r.match('PUT', '/nothing'), null);
});
