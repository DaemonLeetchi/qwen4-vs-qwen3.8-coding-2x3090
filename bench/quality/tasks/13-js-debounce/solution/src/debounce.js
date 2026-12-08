/**
 * Retourne une version "debounced" de fn : fn n'est appelée qu'après `wait` ms sans nouvel appel.
 * @param {Function} fn
 * @param {number} wait
 * @param {{leading?: boolean, trailing?: boolean}} [options]
 */
export function debounce(fn, wait, { leading = false, trailing = true } = {}) {
  let timer = null;
  let pendingArgs = null;
  let pendingThis = null;
  let result;

  function invoke() {
    const args = pendingArgs;
    const ctx = pendingThis;
    pendingArgs = pendingThis = null;
    result = fn.apply(ctx, args);
    return result;
  }

  function onTimeout() {
    timer = null;
    if (trailing && pendingArgs) invoke();
    pendingArgs = pendingThis = null;
  }

  function debounced(...args) {
    const isBurstStart = timer === null;
    pendingArgs = args;
    pendingThis = this;
    if (timer !== null) clearTimeout(timer);
    timer = setTimeout(onTimeout, wait);
    if (isBurstStart && leading) invoke();
    return result;
  }

  debounced.cancel = () => {
    if (timer !== null) clearTimeout(timer);
    timer = null;
    pendingArgs = pendingThis = null;
  };

  debounced.flush = () => {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
      if (pendingArgs) invoke();
    }
    return result;
  };

  return debounced;
}
