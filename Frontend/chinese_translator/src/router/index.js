import { createRouter, createWebHistory } from "vue-router";
import Reader from "../views/Reader.vue";
import Flashcard_view from "../views/Flashcard_reader.vue";
import Flashcards from "../views/Flashcards.vue";
import Home from "../views/Home.vue";
import Auth from "../views/RegLog.vue";

const routes = [
  {
    path: "/",
    name: "Home",
    component: Home,
  },
  {
    path: "/documents/:id",
    name: "Reader",
    component: Reader,
  },
  {
    path: "/flashcards",
    name: "Flashcards",
    component: Flashcards,
  },
  {
    path: "/flashcards/:id",
    name: "Flashcard review",
    component: Flashcard_view,
  },
  {
    path: "/auth",
    name: "Authentication",
    component: Auth,
  },
];

const router = createRouter({ history: createWebHistory(), routes });
router.beforeEach((to) => {
  if (to.path !== "/auth" && !localStorage.getItem("user_hash")) {
    return { path: "/auth", replace: true };
  }
});

export default router;
