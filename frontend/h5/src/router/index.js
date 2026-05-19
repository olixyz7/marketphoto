import { createRouter, createWebHistory } from "vue-router";
import H5TabLayout from "../layouts/H5TabLayout.vue";
import LoginPage from "../views/LoginPage.vue";
import SubmitPage from "../views/SubmitPage.vue";
import SuccessPage from "../views/SuccessPage.vue";
import MyApplicationsPage from "../views/MyApplicationsPage.vue";
import ApplicationDetailPage from "../views/ApplicationDetailPage.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", name: "login", component: LoginPage, meta: { public: true } },
    {
      path: "/",
      component: H5TabLayout,
      meta: { requiresAuth: true },
      children: [
        { path: "", name: "submit", component: SubmitPage },
        { path: "my-applications", name: "my-applications", component: MyApplicationsPage },
        {
          path: "applications/:id",
          name: "application-detail",
          component: ApplicationDetailPage,
        },
      ],
    },
    { path: "/success", name: "success", component: SuccessPage, meta: { requiresAuth: true } },
  ],
});

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem("employee_token");
  if (to.meta.requiresAuth && !token) {
    next({ name: "login", query: { redirect: to.fullPath } });
  } else if (to.name === "login" && token) {
    next({ name: "submit" });
  } else {
    next();
  }
});

export default router;
