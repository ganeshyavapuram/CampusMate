/** A date in the browser's time zone, as "YYYY-MM-DD" (the format the API and <input type="date"> use). */
export function dateKey(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function localToday(now: Date = new Date()): string {
  return dateKey(now);
}
