<template>
  <div class="page my-apps-page">
    <header class="page-header">
      <div class="top-bar">
        <span class="user">{{ profile?.name }}（{{ profile?.employee_no }}）</span>
        <van-button size="mini" plain hairline type="primary" class="logout-btn" @click="onLogout">
          退出
        </van-button>
      </div>
      <h1>我的申请</h1>
      <p>查看已提交申请的处理进度</p>
    </header>

    <van-dropdown-menu class="filter-menu">
      <van-dropdown-item v-model="filterStatus" :options="statusFilterOptions" @change="onFilterChange" />
      <van-dropdown-item v-model="filterTime" :options="timeFilterOptions" @change="onTimeFilterChange" />
    </van-dropdown-menu>

    <p v-if="customRangeLabel" class="custom-range-hint">{{ customRangeLabel }}</p>

    <van-pull-refresh v-model="refreshing" @refresh="onRefresh">
      <van-loading v-if="loading && !rows.length" class="page-loading" size="24px" vertical>
        加载中...
      </van-loading>
      <van-empty v-else-if="!loading && !rows.length" description="暂无符合条件的申请" />
      <template v-else>
        <van-cell-group inset class="list-group">
          <van-cell
            v-for="item in rows"
            :key="item.id"
            is-link
            :title="item.application_no"
            @click="goDetail(item.id)"
          >
            <template #value>
              <van-tag :type="statusTagType(displayStatus(item))">
                {{ displayStatusLabel(item) }}
              </van-tag>
            </template>
            <template #label>
              <p class="cell-meta">{{ item.category_name }} · {{ item.store_name || "—" }}</p>
              <p class="cell-meta">
                {{ formatDateTime(item.created_at) }} · {{ item.sku_count }} 个 SKU
              </p>
            </template>
          </van-cell>
        </van-cell-group>
        <div v-if="total > 0" class="pagination-wrap">
          <p class="page-info">共 {{ total }} 条，第 {{ page }} / {{ totalPages }} 页</p>
          <van-pagination
            v-model="page"
            :total-items="total"
            :items-per-page="pageSize"
            :show-page-size="0"
            force-ellipses
            @change="load"
          />
        </div>
      </template>
    </van-pull-refresh>

    <van-calendar
      v-model:show="showDateRange"
      type="range"
      :min-date="minCalendarDate"
      :max-date="maxCalendarDate"
      allow-same-day
      @confirm="onDateRangeConfirm"
    />
  </div>
</template>

<script setup>
defineOptions({ name: "MyApplicationsPage" });

import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { showConfirmDialog, showFailToast } from "vant";
import { clearSession, employeeLogout, fetchMyApplications, getStoredProfile } from "../api";
import {
  STATUS_FILTER_OPTIONS,
  TIME_FILTER_OPTIONS,
  displayStatus,
  displayStatusLabel,
  statusTagType,
} from "../utils/applicationStatus";
import { formatDateTime } from "../utils/datetime";

const router = useRouter();
const profile = ref(getStoredProfile());
const loading = ref(false);
const refreshing = ref(false);
const rows = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = 20;

const filterStatus = ref("");
const filterTime = ref("");
const customDateFrom = ref("");
const customDateTo = ref("");
const showDateRange = ref(false);

const statusFilterOptions = STATUS_FILTER_OPTIONS;
const timeFilterOptions = TIME_FILTER_OPTIONS;

const minCalendarDate = new Date(2024, 0, 1);
const maxCalendarDate = new Date();

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)));

const customRangeLabel = computed(() => {
  if (filterTime.value !== "custom" || !customDateFrom.value) return "";
  if (customDateTo.value && customDateTo.value !== customDateFrom.value) {
    return `自定义：${customDateFrom.value} 至 ${customDateTo.value}`;
  }
  return `自定义：${customDateFrom.value}`;
});

function goDetail(id) {
  router.push({ name: "application-detail", params: { id } });
}

function formatDateParam(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function buildQueryParams() {
  const params = { page: page.value };
  if (filterStatus.value) params.status = filterStatus.value;
  if (filterTime.value === "custom") {
    if (customDateFrom.value) params.created_from = customDateFrom.value;
    if (customDateTo.value) params.created_to = customDateTo.value;
  } else if (filterTime.value) {
    params.time_range = filterTime.value;
  }
  return params;
}

async function load() {
  loading.value = true;
  try {
    const data = await fetchMyApplications(buildQueryParams());
    if (Array.isArray(data)) {
      rows.value = data;
      total.value = data.length;
    } else {
      rows.value = data.results || [];
      total.value = data.count ?? 0;
    }
  } catch (e) {
    showFailToast(e.message || "加载失败");
  } finally {
    loading.value = false;
    refreshing.value = false;
  }
}

function onFilterChange() {
  page.value = 1;
  load();
}

function onTimeFilterChange(value) {
  if (value === "custom") {
    showDateRange.value = true;
    return;
  }
  customDateFrom.value = "";
  customDateTo.value = "";
  page.value = 1;
  load();
}

function onDateRangeConfirm(dates) {
  showDateRange.value = false;
  if (!dates?.length) {
    filterTime.value = "";
    page.value = 1;
    load();
    return;
  }
  customDateFrom.value = formatDateParam(dates[0]);
  customDateTo.value = formatDateParam(dates[dates.length - 1]);
  page.value = 1;
  load();
}

function onRefresh() {
  page.value = 1;
  load();
}

async function onLogout() {
  try {
    await showConfirmDialog({ title: "确认退出登录？" });
    try {
      await employeeLogout();
    } catch {
      /* ignore */
    }
    clearSession();
    router.replace({ name: "login" });
  } catch {
    /* cancelled */
  }
}

onMounted(load);
</script>

<style scoped>
.my-apps-page {
  padding-bottom: 16px;
}
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 13px;
}
.user {
  font-weight: 500;
}
.logout-btn {
  color: #fff !important;
  border-color: rgba(255, 255, 255, 0.65) !important;
}
.filter-menu {
  margin: 0 0 4px;
}
.custom-range-hint {
  margin: 0 12px 8px;
  font-size: 12px;
  color: #969799;
}
.list-group {
  margin: 12px;
}
.cell-meta {
  margin: 2px 0 0;
  font-size: 12px;
  color: #969799;
}
.page-loading {
  display: flex;
  justify-content: center;
  padding: 40px 0;
}
.pagination-wrap {
  margin: 16px 12px 8px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
}
.page-info {
  margin: 0 0 10px;
  text-align: center;
  font-size: 13px;
  color: #646566;
}
</style>
