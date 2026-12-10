import { manilaDate, manilaTime } from './time';

// Track suffixes issued for the current prefix+timestamp so burst writes
// (e.g. saving 175 stock counts within one second) never hit a birthday collision.
let lastBucket = '';
const usedInBucket = new Set<string>();

function randomHex4(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.getRandomValues === 'function') {
    const buf = new Uint16Array(1);
    crypto.getRandomValues(buf);
    return buf[0].toString(16).toUpperCase().padStart(4, '0');
  }
  return Math.floor(Math.random() * 0x10000)
    .toString(16)
    .toUpperCase()
    .padStart(4, '0');
}

/**
 * Phone-made event id, e.g. 'S-20261103-060812-A7F3'.
 * prefix 'S' for sales, 'E' for every other event. Date/time are Manila local.
 * The 4-hex suffix keeps ids unique when two events share the same second.
 */
export function makeId(prefix: 'S' | 'E', now: Date = new Date()): string {
  const date = manilaDate(now).replace(/-/g, '');
  const time = manilaTime(now).replace(/:/g, '');
  const bucket = `${prefix}-${date}-${time}`;

  if (bucket !== lastBucket || usedInBucket.size >= 0xf000) {
    lastBucket = bucket;
    usedInBucket.clear();
  }

  let rand = randomHex4();
  while (usedInBucket.has(rand)) {
    rand = randomHex4();
  }
  usedInBucket.add(rand);

  return `${bucket}-${rand}`;
}
