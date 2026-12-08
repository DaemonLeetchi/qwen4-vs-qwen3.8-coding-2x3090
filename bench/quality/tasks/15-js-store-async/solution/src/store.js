import { readFile, writeFile } from 'node:fs/promises';

/** Stockage clé/valeur persistant dans un fichier JSON. */
export class Store {
  constructor(file) {
    this.file = file;
    this._queue = Promise.resolve();
  }

  async _read() {
    let txt;
    try {
      txt = await readFile(this.file, 'utf8');
    } catch (err) {
      if (err.code === 'ENOENT') return {};
      throw err;
    }
    return JSON.parse(txt);
  }

  _write(data) {
    return writeFile(this.file, JSON.stringify(data));
  }

  /** Sérialise les opérations lecture-modification-écriture. */
  _exclusive(fn) {
    const run = this._queue.then(fn);
    this._queue = run.catch(() => {});
    return run;
  }

  get(key) {
    return this._exclusive(async () => (await this._read())[key]);
  }

  keys() {
    return this._exclusive(async () => Object.keys(await this._read()).sort());
  }

  set(key, value) {
    return this._exclusive(async () => {
      const d = await this._read();
      d[key] = value;
      await this._write(d);
    });
  }

  remove(key) {
    return this._exclusive(async () => {
      const d = await this._read();
      if (!Object.prototype.hasOwnProperty.call(d, key)) return false;
      delete d[key];
      await this._write(d);
      return true;
    });
  }
}
