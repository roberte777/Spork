import { endOfDay, format, isBefore, isSameDay } from "date-fns";

/** `yyyy-MM-dd`, the form meal plan dates take in the API and in element ids */
export function getDayKey(date: Date) {
  return format(date, "yyyy-MM-dd");
}

/** The id of a day's card on the planner, so the day strip can scroll to it */
export function getDayElementId(date: Date) {
  return `mealplan-day-${getDayKey(date)}`;
}

/** Whether the whole day is already over */
export function isPastDay(date: Date, now = new Date()) {
  return isBefore(endOfDay(date), now);
}

/**
 * Date labels for the planner, in the user's locale: weekday and month names, and a date range
 * written the short way ("Nov 29 – Dec 5", "Dec 6 – 12").
 */
export function useMealPlanDateFormat() {
  const i18n = useI18n();

  const formatter = (options: Intl.DateTimeFormatOptions) =>
    computed(() => new Intl.DateTimeFormat(i18n.locale.value, options));

  const weekdayLong = formatter({ weekday: "long" });
  const weekdayNarrow = formatter({ weekday: "narrow" });
  const monthShort = formatter({ month: "short" });
  const monthLong = formatter({ month: "long" });
  const monthYear = formatter({ month: "long", year: "numeric" });
  const monthDay = formatter({ month: "short", day: "numeric" });
  const monthDayYear = formatter({ month: "short", day: "numeric", year: "numeric" });

  function range(start: Date, end: Date) {
    const thisYear = new Date().getFullYear();
    const fmt = start.getFullYear() === thisYear && end.getFullYear() === thisYear ? monthDay.value : monthDayYear.value;
    return isSameDay(start, end) ? fmt.format(start) : fmt.formatRange(start, end);
  }

  function month(date: Date) {
    return date.getFullYear() === new Date().getFullYear()
      ? monthLong.value.format(date)
      : monthYear.value.format(date);
  }

  return {
    weekday: (date: Date) => weekdayLong.value.format(date),
    weekdayLetter: (date: Date) => weekdayNarrow.value.format(date),
    monthShort: (date: Date) => monthShort.value.format(date),
    monthDay: (date: Date) => monthDay.value.format(date),
    month,
    range,
  };
}
