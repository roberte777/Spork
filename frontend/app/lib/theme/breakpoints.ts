/** Width (px) at which the app shell switches from the mobile tab bar to the desktop sidebar */
export const DESKTOP_MIN_WIDTH = 960;

/**
 * Plan width (px) at which the meal planner's grid goes from one column of days to two or more. CSS can't
 * read this, so MealPlanLayout's `@container (min-width: 600px)` query repeats it; change both together.
 */
export const MEALPLAN_MULTI_COLUMN_MIN_WIDTH = 600;
