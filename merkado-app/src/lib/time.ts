// Manila local date/time, independent of the machine timezone, via Intl.
// Asia/Manila is UTC+8 with no daylight saving.

const TZ = 'Asia/Manila';

const partsFmt = new Intl.DateTimeFormat('en-GB', {
  timeZone: TZ,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false,
});

function manilaParts(now: Date): Record<string, string> {
  const map: Record<string, string> = {};
  for (const part of partsFmt.formatToParts(now)) {
    if (part.type !== 'literal') map[part.type] = part.value;
  }
  return map;
}

/** 'YYYY-MM-DD' in Manila local time. */
export function manilaDate(now: Date = new Date()): string {
  const p = manilaParts(now);
  return `${p.year}-${p.month}-${p.day}`;
}

/** 'HH:MM:SS' in Manila local time. */
export function manilaTime(now: Date = new Date()): string {
  const p = manilaParts(now);
  // Some ICU engines emit '24' for midnight; normalise to '00'.
  const hour = p.hour === '24' ? '00' : p.hour;
  return `${hour}:${p.minute}:${p.second}`;
}
