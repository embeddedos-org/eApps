/**
 * EoS Shared — Common Utilities
 * Used by: all JavaScript-based platforms
 */

export function debounce(fn, ms = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

export function throttle(fn, ms = 300) {
  let last = 0;
  return (...args) => {
    const now = Date.now();
    if (now - last >= ms) {
      last = now;
      fn(...args);
    }
  };
}

export function formatBytes(bytes, decimals = 2) {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const abs = Math.abs(bytes);
  // Below 1 byte (and for NaN) stay in bytes; above the last unit stay in it.
  let i = abs >= 1 ? Math.min(Math.floor(Math.log(abs) / Math.log(k)), sizes.length - 1) : 0;
  let value = parseFloat((bytes / Math.pow(k, i)).toFixed(decimals));
  // Rounding can reach k (1048575 B -> "1024 KB"): move up to the next unit.
  if (Math.abs(value) >= k && i < sizes.length - 1) {
    i += 1;
    value = parseFloat((bytes / Math.pow(k, i)).toFixed(decimals));
  }
  return `${value} ${sizes[i]}`;
}

export function formatDate(date, locale = 'en-US') {
  return new Date(date).toLocaleDateString(locale, {
    year: 'numeric', month: 'short', day: 'numeric',
  });
}

export function generateId(prefix = 'eos') {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}

export function deepClone(obj) {
  return typeof structuredClone === 'function' ? structuredClone(obj) : JSON.parse(JSON.stringify(obj));
}

export function isElectron() {
  return typeof window !== 'undefined' &&
    typeof window.process === 'object' &&
    window.process.type === 'renderer';
}

export function isBrowser() {
  return typeof window !== 'undefined' && !isElectron();
}

export function isMobile() {
  return typeof navigator !== 'undefined' && /Mobi|Android/i.test(navigator.userAgent);
}
