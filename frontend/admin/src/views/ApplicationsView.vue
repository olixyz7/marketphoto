<template>
  <div class="page-card">
    <el-tabs v-model="activeTab" @tab-change="onTabChange">
      <el-tab-pane label="全部" name="all" />
      <el-tab-pane label="待审核" name="pending" />
      <el-tab-pane label="已完成" name="done" />
    </el-tabs>
    <div class="toolbar">
      <el-input
        v-model="query.search"
        placeholder="搜索单号/门店/类目/手机号"
        clearable
        style="width: 240px"
        @keyup.enter="load"
      />
      <el-select
        v-if="activeTab === 'all'"
        v-model="query.status"
        placeholder="状态"
        clearable
        style="width: 140px"
      >
        <el-option v-for="s in statusOptions" :key="s.value" :label="s.label" :value="s.value" />
      </el-select>
      <el-button type="primary" @click="load">查询</el-button>
    </div>
    <el-table :data="rows" v-loading="loading" stripe class="applications-table" table-layout="fixed">
      <el-table-column label="申请单号" min-width="168">
        <template #default="{ row }">
          <el-button link type="primary" class="link-no" @click="goDetail(row.id)">
            {{ row.application_no }}
          </el-button>
        </template>
      </el-table-column>
      <el-table-column prop="category_name" label="类目" min-width="112" show-overflow-tooltip />
      <el-table-column prop="store_name" label="门店" width="140" show-overflow-tooltip />
      <el-table-column prop="employee_name" label="员工" min-width="112" show-overflow-tooltip />
      <el-table-column prop="submitter_phone" label="手机号" min-width="132" />
      <el-table-column prop="sku_count" label="SKU 数" min-width="88" align="center" />
      <el-table-column prop="status" label="状态" min-width="120">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" :class="{ 'tag-generating': row.status === 'generating' }">
            <span v-if="row.status === 'generating'" class="gen-pulse-dot" />
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="提交时间" min-width="176">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="108" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="$router.push(`/applications/${row.id}`)">
            查看详情
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      v-model:current-page="page"
      :page-size="20"
      :total="total"
      layout="total, prev, pager, next"
      style="margin-top: 16px; justify-content: flex-end"
      @current-change="load"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

const router = useRouter();
import { listApplications } from "../api";
import { formatDateTime } from "../utils/datetime";

const loading = ref(false);
const rows = ref([]);
const total = ref(0);
const page = ref(1);
const activeTab = ref("all");
const query = reactive({ search: "", status: "" });

const statusOptions = [
  { value: "pending", label: "待审核" },
  { value: "rejected", label: "已驳回" },
  { value: "approved", label: "审核通过" },
  { value: "generating", label: "生成中" },
  { value: "completed", label: "生成完成" },
  { value: "failed", label: "生成失败" },
];

const statusMap = Object.fromEntries(statusOptions.map((s) => [s.value, s.label]));
const statusLabel = (v) => statusMap[v] || v;
const statusType = (v) =>
  ({
    pending: "warning",
    rejected: "info",
    approved: "",
    generating: "info",
    completed: "success",
    failed: "danger",
  }[v] || "");

function goDetail(id) {
  router.push(`/applications/${id}`);
}

function onTabChange() {
  page.value = 1;
  query.status = "";
  load();
}

async function load() {
  loading.value = true;
  try {
    const params = { page: page.value, search: query.search || undefined };
    if (activeTab.value === "pending") {
      params.status = "pending";
    } else if (activeTab.value === "done") {
      params.status__in = "completed,failed";
    } else if (query.status) {
      params.status = query.status;
    }
    const data = await listApplications(params);
    rows.value = data.results || data;
    total.value = data.count ?? rows.value.length;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.applications-table {
  width: 100%;
}
.toolbar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.link-no {
  padding: 0;
  font-weight: 500;
}
.tag-generating {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.gen-pulse-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  animation: gen-pulse 1.2s ease-in-out infinite;
}
@keyframes gen-pulse {
  0%,
  100% {
    opacity: 0.35;
    transform: scale(0.85);
  }
  50% {
    opacity: 1;
    transform: scale(1);
  }
}
</style>
