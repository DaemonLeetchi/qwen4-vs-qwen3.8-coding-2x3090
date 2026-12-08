function splitPath(path) {
  const trimmed = path.length > 1 ? path.replace(/\/+$/, '') : path;
  return trimmed === '/' || trimmed === '' ? [] : trimmed.slice(1).split('/');
}

function compile(path) {
  const segs = splitPath(path);
  const dynamic = segs.filter((s) => s.startsWith(':') || s === '*').length;
  return { segs, dynamic };
}

function matchSegs(routeSegs, urlSegs) {
  const params = {};
  for (let i = 0; i < routeSegs.length; i++) {
    const rs = routeSegs[i];
    if (rs === '*' && i === routeSegs.length - 1) {
      if (i >= urlSegs.length) return null;
      params['*'] = urlSegs.slice(i).map(decodeURIComponent).join('/');
      return params;
    }
    const us = urlSegs[i];
    if (us === undefined || us === '') return null;
    if (rs.startsWith(':')) params[rs.slice(1)] = decodeURIComponent(us);
    else if (rs !== us) return null;
  }
  return routeSegs.length === urlSegs.length ? params : null;
}

export class Router {
  constructor() {
    this.routes = [];
  }

  add(method, path, handler) {
    this.routes.push({ method: method.toUpperCase(), path, handler, ...compile(path), order: this.routes.length });
    return this;
  }

  get(path, handler) { return this.add('GET', path, handler); }
  post(path, handler) { return this.add('POST', path, handler); }
  put(path, handler) { return this.add('PUT', path, handler); }
  delete(path, handler) { return this.add('DELETE', path, handler); }

  /** Retourne { handler, params, query }, { error: 405, allow } ou null. */
  match(method, url) {
    const qi = url.indexOf('?');
    const path = qi === -1 ? url : url.slice(0, qi);
    const query = {};
    if (qi !== -1) for (const [k, v] of new URLSearchParams(url.slice(qi + 1))) query[k] = v;
    const urlSegs = splitPath(path);
    const m = method.toUpperCase();
    const candidates = [];
    for (const r of this.routes) {
      const params = matchSegs(r.segs, urlSegs);
      if (params) candidates.push({ r, params });
    }
    if (candidates.length === 0) return null;
    candidates.sort((a, b) => a.r.dynamic - b.r.dynamic || a.r.order - b.r.order);
    const hit = candidates.find((c) => c.r.method === m);
    if (hit) return { handler: hit.r.handler, params: hit.params, query };
    return { error: 405, allow: [...new Set(candidates.map((c) => c.r.method))].sort() };
  }
}
