import { createRouter, createWebHistory } from "vue-router";
import Reader from "../views/Reader.vue";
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
    path: "/documents/:id/flashcards",
    name: "Flashcards",
    component: Flashcards,
  },
  {
    path: "/auth",
    name: "Authentication",
    component: Auth,
  },
];

const router = createRouter({ history: createWebHistory(), routes });
export default router;
