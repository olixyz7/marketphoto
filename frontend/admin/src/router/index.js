import { createRouter, createWebHistory } from "vue-router";
import LoginView from "../views/LoginView.vue";
import LayoutView from "../layouts/LayoutView.vue";
import ApplicationsView from "../views/ApplicationsView.vue";
import ApplicationDetailView from "../views/ApplicationDetailView.vue";
import GenerationsView from "../views/GenerationsView.vue";
import CategoriesView from "../views/CategoriesView.vue";
import PromptsView from "../views/PromptsView.vue";
import SystemSettingsView from "../views/SystemSettingsView.vue";
import StoresView from "../views/StoresView.vue";
import EmployeesView from "../views/EmployeesView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", name: "login", component: LoginView },
    {
      path: "/",
      component: LayoutView,
      meta: { requiresAuth: true },
      children: [
        { path: "", redirect: "/applications" },
        { path: "applications", name: "applications", component: ApplicationsView },
        {
          path: "applications/:id",
          name: "application-detail",
          component: ApplicationDetailView,
        },
        { path: "generations", name: "generations", component: GenerationsView },
        { path: "categories", name: "categories", component: CategoriesView },
        { path: "prompts", name: "prompts", component: PromptsView },
        { path: "stores", name: "stores", component: StoresView },
        { path: "employees", name: "employees", component: EmployeesView },
        { path: "settings", name: "settings", component: SystemSettingsView },
      ],
    },
  ],
});

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem("admin_token");
  if (to.meta.requiresAuth && !token) next({ name: "login" });
  else if (to.name === "login" && token) next({ name: "applications" });
  else next();
});

export default router;
