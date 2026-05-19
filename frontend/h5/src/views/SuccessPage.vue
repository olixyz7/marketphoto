<template>
  <div class="page success-page">
    <header class="page-header page-header--compact">
      <h1>超市拍品电商图</h1>
    </header>

    <div class="success-body">
      <div class="success-icon" aria-hidden="true">
        <van-icon name="success" size="48" color="#fff" />
      </div>
      <h2 class="success-title">提交成功</h2>
      <p class="success-hint">工作人员将在后台进行审核</p>

      <div class="success-card">
        <div class="success-card-row">
          <span class="label">产品类目</span>
          <span class="value">{{ category }}</span>
        </div>
        <div class="success-card-divider" />
        <div class="success-card-row">
          <span class="label">提交商品</span>
          <span class="value">{{ count }} 个 SKU</span>
        </div>
        <p class="success-card-summary">
          已提交「{{ category }}」类目下的 {{ count }} 个产品
        </p>
      </div>
    </div>

    <div class="footer-bar footer-bar--stack">
      <van-button type="primary" block round @click="goAgain">再提交一条</van-button>
      <van-button plain block round style="margin-top: 10px" @click="goMyApplications">查看我的申请</van-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();
const category = computed(() => route.query.category || "-");
const count = computed(() => route.query.count || "0");

function goAgain() {
  router.replace({ name: "submit" });
}

function goMyApplications() {
  router.replace({ name: "my-applications" });
}
</script>

<style scoped>
.success-page {
  padding-bottom: 88px;
  background: #f5f7fa;
}

.page-header--compact {
  padding-bottom: 20px;
}

.success-body {
  padding: 32px 16px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.success-icon {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: linear-gradient(135deg, #0d9488, #14b8a6);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 24px rgba(20, 184, 166, 0.35);
  margin-bottom: 20px;
}

.success-title {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 600;
  color: #1f2937;
}

.success-hint {
  margin: 0 0 24px;
  font-size: 14px;
  color: #64748b;
}

.success-card {
  width: 100%;
  max-width: 360px;
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  border: 1px solid #e2e8f0;
}

.success-card-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 15px;
}

.success-card-row .label {
  color: #64748b;
}

.success-card-row .value {
  color: #1f2937;
  font-weight: 600;
}

.success-card-divider {
  height: 1px;
  background: #f1f5f9;
  margin: 12px 0;
}

.success-card-summary {
  margin: 14px 0 0;
  padding-top: 12px;
  border-top: 1px dashed #e2e8f0;
  font-size: 14px;
  color: #0f766e;
  text-align: center;
  line-height: 1.5;
}
.footer-bar--stack {
  display: flex;
  flex-direction: column;
}
</style>
