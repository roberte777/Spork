/**
 * A duration for tight spots like recipe cards: "45 min", "1 hr 30 min", using the browser's short
 * unit names for the locale. Returns "" when there is no duration.
 */
export function compactDuration(seconds: number | null | undefined, locale: string): string {
  if (!seconds || seconds <= 0) {
    return "";
  }

  const totalMinutes = Math.max(1, Math.round(seconds / 60));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;

  const format = (value: number, unit: "hour" | "minute") =>
    new Intl.NumberFormat(locale, { style: "unit", unit, unitDisplay: "short" }).format(value);

  if (!hours) {
    return format(minutes, "minute");
  }
  return minutes ? `${format(hours, "hour")} ${format(minutes, "minute")}` : format(hours, "hour");
}
