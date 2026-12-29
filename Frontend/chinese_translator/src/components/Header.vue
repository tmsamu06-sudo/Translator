<script setup>
import { computed } from "vue";
import { stateStore } from "../store/store";

const store = stateStore();
const initials = computed(() => {
  const parts = store.user?.name?.trim().split(/\s+/) ?? [];
  return parts.slice(0, 2).map((part) => part.charAt(0)).join("").toUpperCase() || "人";
});

function logout() {
  localStorage.removeItem("user_hash");
  store.$reset();
}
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
        <li><RouterLink to="/flashcards">Vocabulary</RouterLink></li>
      </ul>
    </div>
    <div class="right">
      <div class="profile">
        <span class="name">{{ store.user?.name }}</span>
        <button
          type="button"
          class="profile-picture"
          popovertarget="profile-menu"
          aria-label="Profile menu"
        >
          {{ initials }}
        </button>
        <div id="profile-menu" popover>
          <button type="button" class="logout" @click="logout">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
              stroke-linejoin="round" aria-hidden="true">
              <path d="M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M10 12h11m-4-4 4 4-4 4" />
            </svg>
            Log out
          </button>
        </div>
      </div>
    </div>
  </header>
</template>
<style scoped>
header {
  position: sticky;
  top: 0;
  z-index: 10;
  background: white;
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
  gap: var(--item-gap);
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
  gap: var(--group-gap);
  margin-left: calc(var(--group-gap) - var(--item-gap));
}

a {
  color: black;
  text-decoration: none;
  transition: 0.2s ease;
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

.profile button {
  border: 0;
  cursor: pointer;
  font: inherit;
}

.profile button:focus-visible {
  outline: 2px solid #245cff;
  outline-offset: 2px;
}

#profile-menu {
  position: fixed;
  inset: 60px 20px auto auto;
  overflow: visible;
  margin: 0;
  padding: 6px;
  border: 1px solid #e1e9f5;
  border-radius: 13px;
  box-shadow: 0 10px 26px #1525401a;
  background: white;
}

#profile-menu::before {
  content: "";
  position: absolute;
  top: -7px;
  right: 10px;
  width: 12px;
  height: 12px;
  background: white;
  border-top: 1px solid #e1e9f5;
  border-left: 1px solid #e1e9f5;
  transform: rotate(45deg);
  pointer-events: none;
}

.profile .logout {
  display: flex;
  align-items: center;
  gap: var(--item-gap);
  width: 144px;
  padding: 12px;
  background: transparent;
  color: #b52b40;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
}

.logout:hover { background: #fff0f2; }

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
  margin-right: var(--item-gap);
}

.left,
.profile-picture {
  flex-shrink: 0;
}

a {
  display: flex;
  align-items: center;
  min-height: 44px;
}

@media (max-width: 600px) {
  #profile-menu { right: 12px; }
  .name {
    display: none;
  }
  .left {
    margin-left: 12px;
  }
  .right {
    margin: 0 12px;
  }
  li {
    font-size: 14px;
  }
}

@media (max-width: 360px) {
  .logo-text {
    display: none;
  }
}
</style>
