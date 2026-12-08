export class Router {
  constructor() {
    this.routes = [];
  }

  add(method, path, handler) {
    this.routes.push({ method: method.toUpperCase(), path, handler });
    return this;
  }

  get(path, handler) { return this.add('GET', path, handler); }
  post(path, handler) { return this.add('POST', path, handler); }
  put(path, handler) { return this.add('PUT', path, handler); }
  delete(path, handler) { return this.add('DELETE', path, handler); }

  /** Retourne { handler, params } ou null. */
  match(method, url) {
    const path = url.split('?')[0];
    for (const r of this.routes) {
      if (r.method === method.toUpperCase() && r.path === path) {
        return { handler: r.handler, params: {} };
      }
    }
    return null;
  }
}
