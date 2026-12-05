import { describe, expect, test } from "vitest";
import { effectScope, nextTick, ref } from "vue";
import { useImmersiveMode } from "./use-immersive-mode";

describe("useImmersiveMode", () => {
  test("is off until a page asks for it, and follows that page's condition", async () => {
    const { immersive } = useImmersiveMode();
    expect(immersive.value).toBe(false);

    const cooking = ref(false);
    const scope = effectScope();
    scope.run(() => useImmersiveMode(cooking));
    expect(immersive.value).toBe(false);

    cooking.value = true;
    await nextTick();
    expect(immersive.value).toBe(true);

    cooking.value = false;
    await nextTick();
    expect(immersive.value).toBe(false);

    scope.stop();
  });

  test("turns off when the page that asked for it goes away", () => {
    const { immersive } = useImmersiveMode();
    const scope = effectScope();
    scope.run(() => useImmersiveMode(() => true));
    expect(immersive.value).toBe(true);

    scope.stop();
    expect(immersive.value).toBe(false);
  });

  test("stays on while any page still asks for it", async () => {
    const { immersive } = useImmersiveMode();
    const editing = ref(true);
    const first = effectScope();
    const second = effectScope();
    first.run(() => useImmersiveMode(editing));
    second.run(() => useImmersiveMode(() => true));

    editing.value = false;
    await nextTick();
    expect(immersive.value).toBe(true);

    second.stop();
    expect(immersive.value).toBe(false);
    first.stop();
  });
});
