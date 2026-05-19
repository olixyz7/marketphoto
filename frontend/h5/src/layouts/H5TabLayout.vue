<template>
  <div class="h5-tab-layout">
    <router-view v-slot="{ Component, route: r }">
      <keep-alive :include="['SubmitPage', 'MyApplicationsPage']">
        <component :is="Component" :key="r.name === 'application-detail' ? r.fullPath : r.name" />
      </keep-alive>
    </router-view>
    <van-tabbar route safe-area-inset-bottom>
      <van-tabbar-item replace :to="{ name: 'submit' }" icon="photograph">
        提交申请
      </van-tabbar-item>
      <van-tabbar-item replace :to="{ name: 'my-applications' }" icon="orders-o">
        我的申请
      </van-tabbar-item>
    </van-tabbar>
  </div>
</template>

<script setup>
defineOptions({ name: "H5TabLayout" });
</script>

<style scoped>
.h5-tab-layout {
  min-height: 100vh;
  padding-bottom: 50px;
}
</style>
