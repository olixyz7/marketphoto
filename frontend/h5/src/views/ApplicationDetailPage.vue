<template>
  <div class="page detail-page">
    <van-nav-bar title="申请详情" left-arrow fixed placeholder @click-left="$router.back()" />

    <van-loading v-if="loading" class="page-loading" size="24px" vertical>加载中...</van-loading>

    <template v-else-if="app">
      <div class="status-banner" :class="`status-banner--${viewStatus}`">
        <p class="status-title">{{ displayStatusLabel(app) }}</p>
        <p v-if="statusHintText" class="status-hint">{{ statusHintText }}</p>
      </div>

      <van-cell-group inset class="section">
        <van-cell title="申请单号" :value="app.application_no" />
        <van-cell title="类目" :value="app.category_name" />
        <van-cell title="门店" :value="app.store_name || '-'" />
        <van-cell title="SKU 数量" :value="`${app.sku_count} 个`" />
        <van-cell title="提交时间" :value="formatDateTime(app.created_at)" />
      </van-cell-group>

      <van-notice-bar
        v-if="viewStatus === 'rejected' && app.reject_reason"
        wrapable
        color="#b45309"
        background="#fffbeb"
        left-icon="info-o"
        :text="`驳回原因：${app.reject_reason}`"
        style="margin: 12px"
      />

      <h3 class="section-title">商品明细</h3>
      <div v-for="(sku, index) in app.skus || []" :key="sku.id" class="sku-card">
        <div class="sku-card-title">
          <span>{{ index + 1 }}. {{ sku.name }}</span>
        </div>
        <p class="sku-meta">{{ sku.size }} · ¥{{ sku.price }}</p>

        <p class="img-label">实拍图</p>
        <div class="img-row">
          <van-image
            v-for="img in sku.images"
            :key="img.id"
            :src="mediaUrl(img.image_url)"
            width="72"
            height="72"
            fit="cover"
            radius="6"
            @click="previewImage(mediaUrl(img.image_url))"
          />
        </div>
      </div>
    </template>

    <van-empty v-else description="申请不存在" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { showFailToast, showImagePreview } from "vant";
import { fetchMyApplicationDetail } from "../api";
import {
  STATUS_HINTS,
  displayStatus,
  displayStatusLabel,
} from "../utils/applicationStatus";
import { formatDateTime } from "../utils/datetime";
import { mediaUrl } from "../utils/media";

const route = useRoute();
const loading = ref(true);
const app = ref(null);

const viewStatus = computed(() => displayStatus(app.value));
const statusHintText = computed(() => STATUS_HINTS[viewStatus.value] || "");

function previewImage(url) {
  showImagePreview([url]);
}

async function load() {
  loading.value = true;
  try {
    app.value = await fetchMyApplicationDetail(route.params.id);
  } catch (e) {
    showFailToast(e.message || "加载失败");
    app.value = null;
  } finally {
    loading.value = false;
  }
}

onMounted(() => load());
</script>

<style scoped>
.detail-page {
  padding-bottom: 56px;
}
.page-loading {
  display: flex;
  justify-content: center;
  padding: 48px 0;
}
.status-banner {
  margin: 12px;
  padding: 16px;
  border-radius: 12px;
  color: #fff;
}
.status-banner--pending {
  background: linear-gradient(135deg, #d97706, #f59e0b);
}
.status-banner--rejected {
  background: linear-gradient(135deg, #dc2626, #ef4444);
}
.status-banner--approved {
  background: linear-gradient(135deg, #0d9488, #14b8a6);
}
.status-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}
.status-hint {
  margin: 8px 0 0;
  font-size: 13px;
  opacity: 0.92;
  line-height: 1.45;
}
.section {
  margin-top: 4px;
}
.section-title {
  margin: 16px 12px 8px;
  font-size: 15px;
  font-weight: 600;
  color: #374151;
}
.detail-page .sku-card {
  margin-left: 12px;
  margin-right: 12px;
}
.sku-meta {
  margin: 0 0 8px;
  font-size: 13px;
  color: #6b7280;
}
.img-label {
  margin: 0 0 6px;
  font-size: 12px;
  color: #9ca3af;
}
.img-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
