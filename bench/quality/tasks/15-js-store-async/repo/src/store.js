import fs from 'node:fs';

/** Stockage clé/valeur persistant dans un fichier JSON. */
export class Store {
  constructor(file) {
    this.file = file;
  }

  _read(cb) {
    fs.readFile(this.file, 'utf8', (err, txt) => {
      if (err && err.code === 'ENOENT') return cb(null, {});
      if (err) return cb(err);
      cb(null, JSON.parse(txt));
    });
  }

  _write(data, cb) {
    fs.writeFile(this.file, JSON.stringify(data), cb);
  }

  get(key, cb) {
    this._read((err, d) => (err ? cb(err) : cb(null, d[key])));
  }

  set(key, value, cb) {
    this._read((err, d) => {
      if (err) return cb(err);
      d[key] = value;
      this._write(d, cb);
    });
  }

  remove(key, cb) {
    this._read((err, d) => {
      if (err) return cb(err);
      delete d[key];
      this._write(d, cb);
    });
  }
}
