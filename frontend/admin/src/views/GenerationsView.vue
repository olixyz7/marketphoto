<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 140px">
        <el-option v-for="opt in statusOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
      </el-select>
      <el-button type="primary" @click="onSearch">查询</el-button>
    </div>
    <el-table :data="rows" v-loading="loading" stripe>
      <el-table-column label="申请单号" width="150">
        <template #default="{ row }">
          <el-button
            v-if="row.application"
            link
            type="primary"
            class="link-no"
            @click="goApplication(row.application)"
          >
            {{ row.application_no }}
          </el-button>
          <span v-else>{{ row.application_no || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="sku_name" label="SKU" width="120" show-overflow-tooltip />
      <el-table-column label="状态" width="120" align="center">
        <template #default="{ row }">
          <el-tag
            :type="statusTagType(row.status)"
            :effect="row.status === 'failed' ? 'dark' : 'light'"
            :class="{ 'tag-running': row.status === 'running' || row.status === 'pending' }"
            round
          >
            <span
              v-if="row.status === 'running' || row.status === 'pending'"
              class="status-pulse-dot"
            />
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="模型" width="140">
        <template #default="{ row }">
          <el-tooltip v-if="row.model_name" placement="top" :content="modelDetail(row)">
            <span class="ellipsis">{{ row.model_name }}</span>
          </el-tooltip>
          <span v-else class="muted">-</span>
        </template>
      </el-table-column>
      <el-table-column label="描述词" min-width="200">
        <template #default="{ row }">
          <el-tooltip v-if="row.prompt" placement="top" :show-after="200" popper-class="prompt-tooltip">
            <template #content>
              <pre class="prompt-pre">{{ row.prompt }}</pre>
            </template>
            <span class="ellipsis prompt-cell">{{ row.prompt }}</span>
          </el-tooltip>
          <span v-else class="muted">-</span>
        </template>
      </el-table-column>
      <el-table-column label="生成时间" width="180">
        <template #default="{ row }">{{ formatDateTime(row.finished_at) }}</template>
      </el-table-column>
      <el-table-column label="结果" width="100">
        <template #default="{ row }">
          <img
            v-if="row.result_image_url"
            :src="mediaUrl(row.result_image_url)"
            class="img-thumb"
            @click="preview(row.result_image_url)"
          />
        </template>
      </el-table-column>
      <el-table-column prop="error_message" label="失败原因" show-overflow-tooltip />
    </el-table>
    <el-pagination
      v-model:current-page="page"
      :page-size="pageSize"
      :total="total"
      layout="total, prev, pager, next"
      style="margin-top: 16px; justify-content: flex-end"
      @current-change="load"
    />
    <el-image-viewer v-if="previewUrl" :url-list="[previewUrl]" @close="previewUrl = ''" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { listGenerations, mediaUrl } from "../api";
import { formatDateTime } from "../utils/datetime";

const router = useRouter();

const statusOptions = [
  { value: "pending", label: "排队中" },
  { value: "running", label: "生成中" },
  { value: "success", label: "成功" },
  { value: "failed", label: "失败" },
];

const statusMap = Object.fromEntries(statusOptions.map((o) => [o.value, o.label]));

function statusLabel(status) {
  return statusMap[status] || status || "—";
}

function statusTagType(status) {
  return (
    {
      pending: "warning",
      running: "info",
      success: "success",
      failed: "danger",
    }[status] || "info"
  );
}

function goApplication(applicationId) {
  router.push(`/applications/${applicationId}`);
}

const loading = ref(false);
const rows = ref([]);
const total = ref(0);
const page = ref(1);
const pageSize = 20;
const query = reactive({ status: "" });
const previewUrl = ref("");

function modelDetail(row) {
  const p = row.params || {};
  const parts = [row.model_name];
  if (p.size) parts.push(`size: ${p.size}`);
  if (p.quality) parts.push(`quality: ${p.quality}`);
  return parts.join(" · ");
}

function onSearch() {
  page.value = 1;
  load();
}

async function load() {
  loading.value = true;
  try {
    const data = await listGenerations({
      page: page.value,
      status: query.status || undefined,
    });
    rows.value = data.results || data;
    total.value = data.count ?? rows.value.length;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

function preview(url) {
  previewUrl.value = mediaUrl(url);
}

onMounted(load);
</script>

<style scoped>
.ellipsis {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: bottom;
}
.prompt-cell {
  max-width: 280px;
  cursor: help;
}
.muted {
  color: #909399;
}
.link-no {
  padding: 0;
  font-weight: 500;
}
.tag-running {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}
.status-pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
  animation: status-pulse 1.2s ease-in-out infinite;
}
@keyframes status-pulse {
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

<style>
.prompt-tooltip {
  max-width: 480px;
}
.prompt-tooltip .prompt-pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: inherit;
  font-size: 13px;
  line-height: 1.5;
}
</style>
