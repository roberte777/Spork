import { useUserApi } from "~/composables/api";
import type { UserRatingSummary } from "~/lib/api/types/user";

const userRatings = ref<UserRatingSummary[]>([]);
const ready = ref(false);

/** Bumped by every fetch (and by a reset), so only the newest answer is kept */
let latestRequest = 0;
let latestFetch: Promise<void> | null = null;
/** The first load, shared by every component that mounts while it runs */
let firstLoad: Promise<void> | null = null;

export function resetUserSelfRatings() {
  latestRequest++;
  latestFetch = null;
  firstLoad = null;
  userRatings.value = [];
  ready.value = false;
}

function fetchRatings(): Promise<void> {
  const request = ++latestRequest;
  const api = useUserApi();
  latestFetch = api.users.getSelfRatings().then(({ data }) => {
    // A newer fetch started meanwhile (say, after a change was saved); this answer may predate it
    if (request !== latestRequest) {
      return;
    }
    // A failed fetch keeps what's on screen rather than clearing every heart and rating
    if (!data) {
      return;
    }
    userRatings.value = data.ratings || [];
    ready.value = true;
  });
  return latestFetch;
}

export const useUserSelfRatings = function () {
  const auth = useSporkAuth();

  function loadUserRatings() {
    if (!auth.user.value) {
      return;
    }
    if (firstLoad) {
      return;
    }
    // A reset can start a new first load before this one settles; only clear our own
    const load: Promise<void> = fetchRatings().finally(() => {
      if (firstLoad === load) {
        firstLoad = null;
      }
    });
    firstLoad = load;
  }

  /** Fetch the ratings again and wait until the newest answer is in, e.g. after saving a change */
  async function refreshUserRatings() {
    if (!auth.user.value) {
      return;
    }

    let current = fetchRatings();
    await current;
    while (latestFetch && latestFetch !== current) {
      current = latestFetch;
      await current;
    }
  }

  async function setRating(slug: string, rating: number | null, isFavorite: boolean | null) {
    const api = useUserApi();

    const userId = auth.user.value?.id || "";
    await api.users.setRating(userId, slug, rating, isFavorite);

    await refreshUserRatings();
  }

  if (!ready.value) {
    loadUserRatings();
  }

  return {
    userRatings,
    refreshUserRatings,
    setRating,
    ready,
  };
};
