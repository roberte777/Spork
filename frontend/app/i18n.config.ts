// CODE_GEN_ID: DATE_LOCALES
import * as enUS from "./lang/dateTimeFormats/en-US.json";

const datetimeFormats = {
  "en-US": enUS,
};
// END: DATE_LOCALES

export default defineI18nConfig(() => {
  return {
    legacy: false,
    locale: "en-US",
    availableLocales: Object.keys(datetimeFormats),
    datetimeFormats: datetimeFormats as any,
    fallbackLocale: "en-US",
    fallbackWarn: true,
  };
});
