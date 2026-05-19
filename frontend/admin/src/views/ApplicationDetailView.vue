<template>
  <div v-loading="loading" class="page-card">
    <el-page-header @back="$router.back()" style="margin-bottom: 16px" />

    <GenerationProgressPanel
      v-if="showGenerationProgress"
      :progress="progress"
      :active="isGenerationLocked"
    />

    <el-descriptions v-if="app" :column="2" border>
      <el-descriptions-item label="申请单号">{{ app.application_no }}</el-descriptions-item>
      <el-descriptions-item label="类目">{{ app.category_name }}</el-descriptions-item>
      <el-descriptions-item label="门店">{{ app.store_name || "-" }}</el-descriptions-item>
      <el-descriptions-item label="手机号">{{ app.submitter_phone || "-" }}</el-descriptions-item>
      <el-descriptions-item label="状态">
        <el-tag :type="statusTagType(app.status)">{{ statusLabel(app.status) }}</el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="提交时间">{{ formatDateTime(app.created_at) }}</el-descriptions-item>
      <el-descriptions-item v-if="app.reject_reason" label="驳回原因" :span="2">
        {{ app.reject_reason }}
      </el-descriptions-item>
    </el-descriptions>

    <div v-if="app" class="actions">
      <el-tooltip :disabled="!isGenerationLocked" content="生图进行中，不可操作" placement="top">
        <span>
          <el-button
            v-if="showApprove"
            type="success"
            :disabled="isGenerationLocked"
            :loading="actionLoading"
            @click="onApprove"
          >
            通过
          </el-button>
        </span>
      </el-tooltip>
      <el-tooltip :disabled="!isGenerationLocked" content="生图进行中，不可操作" placement="top">
        <span>
          <el-button
            v-if="showReject"
            type="danger"
            :disabled="isGenerationLocked"
            @click="showRejectDialog = true"
          >
            驳回
          </el-button>
        </span>
      </el-tooltip>
      <el-tooltip :disabled="canRegenerateAll" :content="regenerateAllTip" placement="top">
        <span>
          <el-button
            v-if="showRegenerateAllBtn"
            type="warning"
            :disabled="!canRegenerateAll"
            :loading="actionLoading"
            @click="onRegenerateAll"
          >
            全部重新生成
          </el-button>
        </span>
      </el-tooltip>
    </div>

    <h3 style="margin-top: 24px">SKU 明细</h3>
    <el-card v-for="sku in app?.skus || []" :key="sku.id" class="sku-block" shadow="never">
      <div class="sku-head">
        <div class="sku-info">
          <h4 class="sku-name">{{ sku.name }}</h4>
          <div class="sku-meta-row">
            <span class="sku-meta-item">
              <span class="sku-meta-label">规格</span>
              <span class="sku-meta-value">{{ sku.size || "—" }}</span>
            </span>
            <span class="sku-meta-divider" aria-hidden="true" />
            <span class="sku-meta-item">
              <span class="sku-meta-label">价格</span>
              <span class="sku-meta-value sku-meta-price">¥{{ sku.price }}</span>
            </span>
            <span v-if="sku.generation_prompt" class="sku-meta-badge">已自定义描述词</span>
          </div>
        </div>
        <div class="sku-actions">
          <el-button
            v-if="skuPromptText(sku)"
            size="small"
            link
            type="primary"
            class="prompt-hover-btn"
            @click="openViewPromptDialog(sku)"
          >
            查看描述词
          </el-button>
          <el-tooltip :disabled="!skuRegenerateDisabled(sku.id)" :content="skuRegenerateTip(sku.id)" placement="top">
            <span>
              <el-button
                v-if="showSkuRegenerateBtn"
                size="small"
                type="warning"
                plain
                :disabled="skuRegenerateDisabled(sku.id)"
                :loading="skuRegenerating === sku.id"
                @click="onRegenerateSku(sku.id)"
              >
                重新生成
              </el-button>
            </span>
          </el-tooltip>
          <el-tooltip :disabled="!skuRegenerateDisabled(sku.id)" :content="skuRegenerateTip(sku.id)" placement="top">
            <span>
              <el-button
                v-if="showSkuRegenerateBtn"
                size="small"
                type="primary"
                plain
                :disabled="skuRegenerateDisabled(sku.id)"
                @click="openPromptDialog(sku)"
              >
                编辑描述词
              </el-button>
            </span>
          </el-tooltip>
        </div>
      </div>
      <div class="img-row">
        <img
          v-for="img in sku.images"
          :key="img.id"
          :src="mediaUrl(img.image_url)"
          class="img-thumb"
        />
      </div>
      <div class="gen-section">
        <div class="gen-section-head">
          <h4 class="gen-section-title">AI 生成</h4>
          <el-tag v-if="isSkuGenerating(sku)" type="info" class="gen-status-tag">
            {{ genStatusLabel(skuGenerationUiState(sku)) }}
          </el-tag>
          <el-tag
            v-else-if="skuLatestGen(sku)"
            :type="genTagType(skuLatestGen(sku).status)"
            class="gen-status-tag"
          >
            {{ genStatusLabel(skuLatestGen(sku).status) }}
          </el-tag>
        </div>
        <p v-if="skuLatestGen(sku)?.error_message && !isSkuGenerating(sku)" class="gen-error">
          {{ skuLatestGen(sku).error_message }}
        </p>
        <div v-if="isSkuGenerating(sku)" class="gen-loading-card">
          <div class="gen-loading-visual">
            <el-skeleton animated>
              <template #template>
                <el-skeleton-item
                  variant="image"
                  style="width: 128px; height: 128px; border-radius: 8px"
                />
              </template>
            </el-skeleton>
            <div class="gen-loading-overlay">
              <el-icon class="gen-spin-lg" :size="32"><Loading /></el-icon>
            </div>
          </div>
          <p class="gen-loading-text">{{ skuLoadingMessage(sku) }}</p>
          <el-progress
            :percentage="100"
            :indeterminate="true"
            :duration="2"
            :show-text="false"
            :stroke-width="4"
            style="max-width: 280px; margin-top: 8px"
          />
        </div>
        <div v-else-if="skuDisplayGenerations(sku).length" class="gen-results-grid">
          <div v-for="gen in skuDisplayGenerations(sku)" :key="gen.id" class="gen-result-card">
            <img
              :src="mediaUrl(gen.result_image_url)"
              class="gen-result-thumb"
              alt="生成图"
              @click="preview(gen.result_image_url)"
            />
            <div class="gen-result-actions">
              <el-button link type="primary" @click="preview(gen.result_image_url)">预览</el-button>
              <el-button link type="primary" @click="download(gen)">下载</el-button>
            </div>
          </div>
        </div>
        <p v-else-if="!skuLatestGen(sku)" class="muted">暂无生成记录</p>
      </div>
    </el-card>

    <el-dialog v-model="showViewPromptDialog" title="描述词详情" width="560px">
      <div v-if="viewPromptForm.model" class="view-prompt-model">
        <span class="view-prompt-label">模型</span>
        <span class="view-prompt-model-text">{{ viewPromptForm.model }}</span>
        <span v-if="viewPromptForm.modelDetail" class="view-prompt-model-sub">{{ viewPromptForm.modelDetail }}</span>
      </div>
      <p class="view-prompt-label" style="margin-top: 12px">描述词</p>
      <pre class="view-prompt-pre">{{ viewPromptForm.text || "—" }}</pre>
      <template #footer>
        <el-button type="primary" @click="showViewPromptDialog = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showRejectDialog" title="驳回申请" width="420px">
      <el-input v-model="rejectReason" type="textarea" rows="4" placeholder="请填写驳回原因" />
      <template #footer>
        <el-button @click="showRejectDialog = false">取消</el-button>
        <el-button type="danger" @click="onReject">确认驳回</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showPromptDialog" :title="`编辑描述词 · ${promptForm.skuName}`" width="560px">
      <p class="dialog-hint">将使用下方描述词调用 AI 生图，并保存为该商品的自定义描述词。</p>
      <p class="dialog-hint muted">当前模型：{{ promptForm.modelName || "—" }}</p>
      <el-input v-model="promptForm.text" type="textarea" :rows="8" placeholder="请输入生图描述词" />
      <el-button link type="primary" style="margin-top: 8px" @click="resetPromptToDefault">
        恢复为模板默认描述词
      </el-button>
      <template #footer>
        <el-button @click="showPromptDialog = false">取消</el-button>
        <el-button
          type="primary"
          :loading="skuRegenerating === promptForm.skuId"
          :disabled="!promptForm.text.trim() || skuRegenerateDisabled(promptForm.skuId)"
          @click="onRegenerateWithPrompt"
        >
          保存并重新生成
        </el-button>
      </template>
    </el-dialog>

    <el-image-viewer v-if="previewUrl" :url-list="[previewUrl]" @close="previewUrl = ''" />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Loading } from "@element-plus/icons-vue";
import {
  approveApplication,
  getApplication,
  mediaUrl,
  regenerateApplication,
  regenerateApplicationSku,
  rejectApplication,
} from "../api";
import GenerationProgressPanel from "../components/GenerationProgressPanel.vue";
import { formatDateTime } from "../utils/datetime";

const route = useRoute();
const loading = ref(false);
const actionLoading = ref(false);
const skuRegenerating = ref(null);
const app = ref(null);
const showRejectDialog = ref(false);
const showPromptDialog = ref(false);
const showViewPromptDialog = ref(false);
const viewPromptForm = reactive({ skuName: "", text: "", model: "", modelDetail: "" });
const rejectReason = ref("");
const previewUrl = ref("");
const promptForm = reactive({ skuId: null, skuName: "", text: "", defaultPrompt: "", modelName: "" });
let pollTimer = null;

const progress = computed(() => app.value?.generation_progress);
const generations = computed(() => app.value?.generations || []);

const isGenerationLocked = computed(() => {
  if (actionLoading.value || skuRegenerating.value != null) return true;
  if (progress.value?.is_generation_locked) return true;
  return app.value?.status === "generating";
});

const showGenerationProgress = computed(
  () =>
    progress.value?.total_skus > 0 &&
    (isGenerationLocked.value || app.value?.status === "generating")
);

const showApprove = computed(() => ["pending", "failed"].includes(app.value?.status));
const showReject = computed(() => app.value?.status === "pending");
const showRegenerateAllBtn = computed(() =>
  ["completed", "failed", "generating", "approved"].includes(app.value?.status)
);
const showSkuRegenerateBtn = computed(() =>
  ["completed", "failed", "generating", "approved"].includes(app.value?.status)
);

const canRegenerateAll = computed(
  () => progress.value?.can_regenerate_all === true && !isGenerationLocked.value
);

const regenerateAllTip = computed(() => {
  if (isGenerationLocked.value) return "生图进行中，请等待完成";
  if (progress.value?.can_regenerate_all) return "";
  return "须全部 SKU 生图结束后才可整单重新生成";
});

const statusMap = {
  pending: "待审核",
  rejected: "已驳回",
  approved: "审核通过",
  generating: "生成中",
  completed: "生成完成",
  failed: "生成失败",
};

function statusLabel(s) {
  return statusMap[s] || s;
}
function statusTagType(s) {
  return { pending: "warning", completed: "success", failed: "danger", generating: "info" }[s] || "";
}
function genTagType(s) {
  return { success: "success", failed: "danger", running: "info", pending: "info" }[s] || "info";
}

const genStatusMap = {
  success: "生成成功",
  failed: "生成失败",
  running: "生成中",
  pending: "排队中",
  waiting: "排队中",
};

function genStatusLabel(s) {
  return genStatusMap[s] || s;
}

function skuGenerationUiState(sku) {
  const gen = skuLatestGen(sku);
  if (gen?.status === "running") return "running";
  if (gen?.status === "pending") return "pending";
  if (gen?.status === "success" || gen?.status === "failed") return gen.status;
  if (app.value?.status === "generating") return "waiting";
  return "idle";
}

function isSkuGenerating(sku) {
  if (skuRegenerating.value === sku.id) return true;
  return ["running", "pending", "waiting"].includes(skuGenerationUiState(sku));
}

function skuLoadingMessage(sku) {
  const state = skuGenerationUiState(sku);
  if (state === "waiting") return "排队等待生成…预计等待时间 2-5 分钟";
  if (state === "pending") return "任务已提交，即将开始…预计等待时间 2-5 分钟";
  return "正在生成主图…预计等待时间 2-5 分钟";
}

function skuLatestGen(sku) {
  return sku.latest_generation || latestGen(sku.id);
}

/** 可展示的成功生成图（支持后续多图） */
function skuDisplayGenerations(sku) {
  const withImage = generations.value.filter(
    (g) => g.sku === sku.id && g.result_image_url && g.status === "success"
  );
  if (withImage.length) {
    return [...withImage].sort((a, b) => b.id - a.id);
  }
  const latest = skuLatestGen(sku);
  if (latest?.result_image_url && latest.status === "success") {
    return [latest];
  }
  return [];
}

function latestGen(skuId) {
  const list = generations.value.filter((g) => g.sku === skuId);
  if (!list.length) return null;
  return [...list].sort((a, b) => b.id - a.id)[0];
}

function skuPromptText(sku) {
  const gen = skuLatestGen(sku);
  return gen?.prompt || sku.generation_prompt || sku.default_prompt || "";
}

function skuGenMeta(sku) {
  const gen = skuLatestGen(sku);
  const model = gen?.model_name || gen?.params?.model || "";
  const p = gen?.params || {};
  const parts = [];
  if (model) parts.push(model);
  if (p.size) parts.push(`size: ${p.size}`);
  if (p.quality) parts.push(`quality: ${p.quality}`);
  return {
    model,
    modelDetail: parts.length ? parts.join(" · ") : "暂无记录",
  };
}

function skuRegenerateDisabled(skuId) {
  if (skuRegenerating.value === skuId) return false;
  if (isGenerationLocked.value && skuRegenerating.value == null) return true;
  const gen = latestGen(skuId);
  if (gen?.status === "running" || gen?.status === "pending") return true;
  if (["pending", "rejected"].includes(app.value?.status)) return true;
  return false;
}

function skuRegenerateTip(skuId) {
  if (isGenerationLocked.value) return "生图进行中，不可重复提交";
  const gen = latestGen(skuId);
  if (gen?.status === "running" || gen?.status === "pending") return "该 SKU 正在生成中";
  return "";
}

function openViewPromptDialog(sku) {
  const meta = skuGenMeta(sku);
  viewPromptForm.skuName = sku.name;
  viewPromptForm.text = skuPromptText(sku);
  viewPromptForm.model = meta.model || "";
  viewPromptForm.modelDetail = meta.modelDetail || "";
  showViewPromptDialog.value = true;
}

function openPromptDialog(sku) {
  const gen = skuLatestGen(sku);
  promptForm.skuId = sku.id;
  promptForm.skuName = sku.name;
  promptForm.defaultPrompt = sku.default_prompt || "";
  promptForm.modelName = gen?.model_name || gen?.params?.model || "";
  promptForm.text =
    sku.generation_prompt || gen?.prompt || sku.default_prompt || "";
  showPromptDialog.value = true;
}

function resetPromptToDefault() {
  promptForm.text = promptForm.defaultPrompt;
}

function startPolling() {
  stopPolling();
  pollTimer = setInterval(() => {
    if (app.value?.status === "generating" || progress.value?.is_generation_locked) {
      load(true);
    } else {
      stopPolling();
    }
  }, 3000);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function isRequestTimeout(err) {
  const msg = typeof err === "string" ? err : err?.message || "";
  return /timeout/i.test(msg);
}

async function handleGenerationTriggerError(err) {
  if (isRequestTimeout(err)) {
    ElMessage.warning("请求超时，但生图可能已在后台执行，正在刷新状态…");
    await load(true);
    startPolling();
    return;
  }
  ElMessage.error(err?.message || "操作失败");
}

async function load(silent = false) {
  if (!silent) loading.value = true;
  try {
    app.value = await getApplication(route.params.id);
    if (app.value?.status === "generating" || app.value?.generation_progress?.is_generation_locked) {
      startPolling();
    }
  } catch (e) {
    if (!silent) ElMessage.error(e.message);
  } finally {
    if (!silent) loading.value = false;
  }
}

async function onApprove() {
  if (isGenerationLocked.value) return;
  const isRetry = app.value?.status === "failed";
  const msg = isRetry
    ? "确认重新审核通过？将清除本单全部 SKU 的旧生图记录，并并发重新生成。预计等待时间 2-5 分钟。"
    : "确认审核通过？将为该申请下全部 SKU 并发触发生图。预计等待时间 2-5 分钟。";
  await ElMessageBox.confirm(msg, "提示");
  actionLoading.value = true;
  try {
    await approveApplication(route.params.id);
    ElMessage.success(isRetry ? "已重新提交，全部 SKU 正在并发重新生图" : "已通过，全部 SKU 正在并发生图");
    startPolling();
    await load(true);
  } catch (e) {
    await handleGenerationTriggerError(e);
  } finally {
    actionLoading.value = false;
  }
}

async function onReject() {
  if (isGenerationLocked.value) return;
  if (!rejectReason.value.trim()) {
    ElMessage.warning("请填写驳回原因");
    return;
  }
  try {
    app.value = await rejectApplication(route.params.id, rejectReason.value);
    showRejectDialog.value = false;
    ElMessage.success("已驳回");
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onRegenerateAll() {
  if (!canRegenerateAll.value) return;
  await ElMessageBox.confirm(
    "确认对该申请下全部 SKU 并发重新生成？将清除旧记录后重新开始。预计等待时间 2-5 分钟。",
    "提示"
  );
  actionLoading.value = true;
  try {
    await regenerateApplication(route.params.id);
    ElMessage.success("已触发全部 SKU 并发重新生成");
    await load(true);
    startPolling();
  } catch (e) {
    await handleGenerationTriggerError(e);
  } finally {
    actionLoading.value = false;
  }
}

async function onRegenerateSku(skuId) {
  if (skuRegenerateDisabled(skuId)) return;
  await ElMessageBox.confirm(
    "确认仅对该 SKU 重新生成？其它 SKU 不受影响。预计等待时间 2-5 分钟。",
    "提示"
  );
  skuRegenerating.value = skuId;
  try {
    await regenerateApplicationSku(route.params.id, skuId);
    ElMessage.success("已触发该 SKU 重新生成");
    startPolling();
    await load(true);
  } catch (e) {
    await handleGenerationTriggerError(e);
  } finally {
    skuRegenerating.value = null;
  }
}

async function onRegenerateWithPrompt() {
  const text = promptForm.text.trim();
  if (!text || skuRegenerateDisabled(promptForm.skuId)) return;
  skuRegenerating.value = promptForm.skuId;
  try {
    await regenerateApplicationSku(route.params.id, promptForm.skuId, {
      prompt: text,
    });
    showPromptDialog.value = false;
    ElMessage.success("已保存描述词并触发重新生成");
    startPolling();
    await load(true);
  } catch (e) {
    await handleGenerationTriggerError(e);
  } finally {
    skuRegenerating.value = null;
  }
}

function preview(url) {
  previewUrl.value = mediaUrl(url);
}

function download(gen) {
  const a = document.createElement("a");
  a.href = mediaUrl(gen.result_image_url);
  a.download = `gen-${gen.id}.jpg`;
  a.target = "_blank";
  a.click();
}

watch(
  () => app.value?.generation_progress?.is_generation_locked,
  (locked) => {
    if (locked || app.value?.status === "generating") startPolling();
    else stopPolling();
  }
);

onMounted(() => load());
onUnmounted(stopPolling);
</script>

<style scoped>
.actions {
  margin-top: 16px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.actions .el-tooltip__trigger,
.sku-head .el-tooltip__trigger {
  display: inline-block;
}
.sku-block {
  margin-top: 12px;
}
.sku-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f2f5;
}
.sku-info {
  flex: 1;
  min-width: 0;
}
.sku-name {
  margin: 0 0 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  line-height: 1.4;
}
.sku-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
}
.sku-meta-item {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  font-size: 13px;
}
.sku-meta-label {
  color: #909399;
  flex-shrink: 0;
}
.sku-meta-label::after {
  content: "：";
}
.sku-meta-value {
  color: #303133;
}
.sku-meta-price {
  font-weight: 600;
  color: #0d9488;
}
.sku-meta-divider {
  width: 1px;
  height: 12px;
  background: #dcdfe6;
  flex-shrink: 0;
}
.sku-meta-badge {
  font-size: 12px;
  color: #0d9488;
  background: #f0fdfa;
  border: 1px solid #99f6e4;
  border-radius: 4px;
  padding: 2px 8px;
  line-height: 1.4;
}
.sku-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
  justify-content: flex-end;
}
.prompt-hover-btn {
  padding: 0 4px;
}
.view-prompt-model {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px 10px;
  padding: 10px 12px;
  background: #f8fafc;
  border-radius: 6px;
  border: 1px solid #ebeef5;
}
.view-prompt-label {
  margin: 0;
  font-size: 13px;
  color: #909399;
  flex-shrink: 0;
}
.view-prompt-label::after {
  content: "：";
}
.view-prompt-model-text {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}
.view-prompt-model-sub {
  font-size: 12px;
  color: #909399;
}
.view-prompt-pre {
  margin: 8px 0 0;
  padding: 12px;
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: inherit;
  font-size: 13px;
  line-height: 1.55;
  color: #606266;
  max-height: 320px;
  overflow-y: auto;
}
.img-row {
  display: flex;
  gap: 8px;
  margin: 8px 0;
  flex-wrap: wrap;
}
.gen-section {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #ebeef5;
}
.gen-section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.gen-section-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
.gen-status-tag {
  flex-shrink: 0;
}
.gen-error {
  margin: 0 0 10px;
  font-size: 13px;
  color: #f56c6c;
  line-height: 1.45;
}
.gen-results-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}
.gen-result-card {
  width: 128px;
  flex-shrink: 0;
}
.gen-result-thumb {
  width: 128px;
  height: 128px;
  object-fit: cover;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  cursor: pointer;
  display: block;
}
.gen-result-actions {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.err {
  color: #f56c6c;
  font-size: 13px;
}
.muted {
  color: #909399;
  font-size: 13px;
}
.dialog-hint {
  margin: 0 0 8px;
  font-size: 13px;
  color: #606266;
}
.gen-loading-card {
  margin-top: 8px;
  padding: 12px;
  border-radius: 8px;
  background: #f8fafc;
  border: 1px dashed #cbd5e1;
}
.gen-loading-visual {
  position: relative;
  width: 128px;
  height: 128px;
}
.gen-loading-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.55);
  border-radius: 8px;
}
.gen-loading-text {
  margin: 10px 0 0;
  font-size: 13px;
  color: #0d9488;
}
.gen-spin-lg {
  color: #0d9488;
  animation: gen-spin 1s linear infinite;
}
@keyframes gen-spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
