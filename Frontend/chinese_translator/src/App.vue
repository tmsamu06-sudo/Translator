<script setup>
import Header from "./components/Header.vue";
import { useRouter } from "vue-router";
import { stateStore } from "./store/store";
import { onMounted, ref, watch } from "vue";

const store = stateStore();
const router = useRouter();
const user = ref(null);
let sessionLoaded = false;

watch(
  () => store.user,
  (newUser) => {
    user.value = newUser;
    if (sessionLoaded && !newUser) {
      router.replace("/auth");
    }
  },
  { immediate: true },
);

onMounted(async () => {
  const userHash = localStorage.getItem("user_hash");

  try {
    store.user = userHash ? JSON.parse(atob(userHash)) : null;
  } catch {
    localStorage.removeItem("user_hash");
    store.user = null;
  }

  sessionLoaded = true;
  if (!store.user) {
    router.replace("/auth");
    return;
  }

  try {
    await store.fetchDocuments(store.user.id);
  } catch (error) {
    console.error("Could not restore documents:", error);
  }
});
</script>

<template>
  <Header v-if="user != null" />
  <RouterView />
</template>
<style>
button {
  outline: none;
}
</style>
