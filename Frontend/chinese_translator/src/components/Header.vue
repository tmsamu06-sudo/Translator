<script setup>
import { ref, computed, watch } from "vue";
import { stateStore } from "../store/store";

const store = stateStore();

const activeDocId = computed(() => store.activeDocumentId);
const documents = computed(() => store.documents);
const vocabularyDocId = computed(
  () =>
    documents.value.some((document) => document.id === activeDocId.value)
      ? activeDocId.value
      : (documents.value[0]?.id ?? null),
);
const user = ref(null);

watch(
  () => store.user,
  (newUser) => {
    if (newUser) {
      user.value = newUser;
    }
  },
  { immediate: true },
);
</script>

<template>
  <header class="header">
    <div class="left">
      <div class="logo">
        <span>汉</span>
      </div>
      <h1 class="logo-text">ZiFlow</h1>
      <ul class="list">
        <li><RouterLink to="/">Home</RouterLink></li>
        <li v-if="vocabularyDocId != null">
          <RouterLink :to="`/documents/${vocabularyDocId}/flashcards`">
            Vocabulary
          </RouterLink>
        </li>
        <li v-else>
          <span class="disabled-link">Vocabulary</span>
        </li>
      </ul>
    </div>
    <div class="right">
      <div class="profile">
        <span class="name">{{ user.name }}</span>
        <div class="profile-picture">FS</div>
      </div>
    </div>
  </header>
</template>
<style scoped>
header {
  display: flex;
  justify-content: space-between;
  box-shadow:
    0 1px 3px 0 rgb(0 0 0 / 0.1),
    0 1px 2px -1px rgb(0 0 0 / 0.1);
  height: 60px;
  align-items: center;
}

.left {
  margin-left: 20px;
  display: flex;
  gap: 10px;
  align-items: center;
}

.logo {
  background-color: oklch(54.6% 0.245 262.881);
  color: white;
  width: 35px;
  height: 35px;
  font-size: 18px;
  border-radius: 10px;
  display: grid;
  place-items: center;
}

.logo-text {
  font-weight: 600;
  color: oklch(21% 0.034 264.665);
  font-size: 16px;
}

.list {
  list-style-type: none;
  display: flex;
}

li {
  margin-left: 20px;
}

a {
  color: black;
  text-decoration: none;
  transition: 0.2s ease;
}

.disabled-link {
  color: #94a3b8;
  cursor: default;
}

a:hover {
  opacity: 0.5;
}

.right {
  min-width: 0;
  margin: 0 20px;
}

.profile {
  display: flex;
  align-items: center;
}

.profile-picture {
  width: 35px;
  height: 35px;
  border-radius: 50%;
  background-color: rgb(153, 165, 165);
  color: white;
  display: grid;
  place-items: center;
}

.name {
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  margin-right: 10px;
}

.left, .profile-picture {
  flex-shrink: 0;
}

a, .disabled-link {
  display: flex;
  align-items: center;
  min-height: 44px;
}

@media (max-width: 600px) {
  .name { display: none; }
  .left { margin-left: 12px; gap: 6px; }
  .right { margin: 0 12px; }
  li { margin-left: 12px; font-size: 14px; }
}

@media (max-width: 360px) {
  .logo-text { display: none; }
}
</style>
