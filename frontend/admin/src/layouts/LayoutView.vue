<template>
  <div class="layout">
    <aside class="layout-aside">
      <div class="logo">超市拍品电商图</div>
      <el-menu
        :default-active="active"
        background-color="#001529"
        text-color="#fff"
        active-text-color="#14b8a6"
        router
      >
        <el-menu-item index="/applications">
          <el-icon><Document /></el-icon>
          <span>申请管理</span>
        </el-menu-item>
        <el-menu-item index="/generations">
          <el-icon><Picture /></el-icon>
          <span>生图记录</span>
        </el-menu-item>
        <el-menu-item index="/stores">
          <el-icon><Shop /></el-icon>
          <span>门店管理</span>
        </el-menu-item>
        <el-menu-item index="/employees">
          <el-icon><User /></el-icon>
          <span>员工管理</span>
        </el-menu-item>
        <el-menu-item index="/categories">
          <el-icon><Grid /></el-icon>
          <span>类目配置</span>
        </el-menu-item>
        <el-menu-item index="/prompts">
          <el-icon><EditPen /></el-icon>
          <span>Prompt 模板</span>
        </el-menu-item>
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <span>系统设置</span>
        </el-menu-item>
      </el-menu>
    </aside>
    <section class="layout-main">
      <header class="layout-header">
        <span>{{ title }}</span>
        <el-button link type="danger" @click="logout">退出登录</el-button>
      </header>
      <main class="layout-content">
        <router-view />
      </main>
    </section>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();
const active = computed(() => route.path);
const titleMap = {
  "/applications": "申请列表",
  "/generations": "生图记录",
  "/stores": "门店管理",
  "/employees": "员工管理",
  "/categories": "类目配置",
  "/prompts": "Prompt 模板",
  "/settings": "系统设置",
};
const title = computed(() => {
  if (route.path.startsWith("/applications/")) return "申请详情";
  return titleMap[route.path] || "管理后台";
});

function logout() {
  localStorage.removeItem("admin_token");
  router.push({ name: "login" });
}
</script>
