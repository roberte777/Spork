<script setup lang="ts">
import { getFavoritesRoute } from "~/composables/use-recipe-explorer-search";

definePageMeta({
  middleware: ["auth"],
});

const route = useRoute();
const auth = useSporkAuth();

await navigateTo(getFavoritesRoute(auth.user.value?.groupSlug || "", route.params.id as string), { replace: true });
</script>
