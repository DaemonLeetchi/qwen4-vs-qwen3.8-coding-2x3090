const FORBIDDEN = new Set(['__proto__', 'constructor', 'prototype']);

function isPlainObject(v) {
  if (v === null || typeof v !== 'object') return false;
  const proto = Object.getPrototypeOf(v);
  return proto === Object.prototype || proto === null;
}

function cloneValue(v) {
  if (Array.isArray(v)) return v.map(cloneValue);
  if (isPlainObject(v)) return mergeInto({}, v);
  return v;
}

function mergeInto(out, source) {
  for (const key of Object.keys(source)) {
    if (FORBIDDEN.has(key)) continue;
    const sv = source[key];
    if (isPlainObject(sv) && isPlainObject(out[key])) {
      out[key] = mergeInto(mergeInto({}, out[key]), sv);
    } else {
      out[key] = cloneValue(sv);
    }
  }
  return out;
}

/** Fusionne récursivement les sources (la dernière gagne) dans un nouvel objet. */
export function deepMerge(target, ...sources) {
  let out = mergeInto({}, target ?? {});
  for (const s of sources) if (s) out = mergeInto(out, s);
  return out;
}
