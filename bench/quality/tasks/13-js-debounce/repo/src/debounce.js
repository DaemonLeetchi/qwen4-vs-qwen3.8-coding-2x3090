/**
 * Retourne une version "debounced" de fn : fn n'est appelée qu'après `wait` ms sans nouvel appel.
 */
export function debounce(fn, wait) {
  let timer;
  return function () {
    clearTimeout(timer);
    timer = setTimeout(fn, wait);
  };
}
