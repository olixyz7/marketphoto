<template>
  <div v-if="visible" class="gen-progress-panel">
    <div class="panel-head">
      <el-icon v-if="active" class="gen-spin" :size="22"><Loading /></el-icon>
      <div class="panel-head-text">
        <strong>{{ active ? "AI 生图进行中" : "生图进度" }}</strong>
        <p v-if="active" class="panel-sub">
          已锁定其它生图操作，请勿重复提交 · 页面将自动刷新 · 预计等待时间 2-5 分钟
        </p>
        <p v-else class="panel-sub">{{ summaryText }}</p>
      </div>
    </div>
    <el-progress
      :percentage="percent"
      :status="progressStatus"
      :stroke-width="10"
      :striped="active"
      :striped-flow="active"
    />
    <div v-if="progress" class="panel-stats">
      <span>共 {{ progress.total_skus }} 个 SKU</span>
      <span class="ok">成功 {{ progress.success }}</span>
      <span v-if="progress.failed" class="fail">失败 {{ progress.failed }}</span>
      <span v-if="progress.running" class="run">生成中 {{ progress.running }}</span>
      <span v-if="progress.pending" class="wait">排队 {{ progress.pending }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { Loading } from "@element-plus/icons-vue";

const props = defineProps({
  progress: { type: Object, default: null },
  active: { type: Boolean, default: false },
});

const visible = computed(() => props.progress && props.progress.total_skus > 0);

const percent = computed(() => {
  const p = props.progress;
  if (!p?.total_skus) return 0;
  const done = p.finished ?? 0;
  let pct = Math.round((done / p.total_skus) * 100);
  if (props.active && pct < 100 && (p.running > 0 || p.pending > 0 || p.no_record > 0)) {
    pct = Math.max(pct, 6);
  }
  return Math.min(pct, 100);
});

const progressStatus = computed(() => {
  const p = props.progress;
  if (!p || props.active) return undefined;
  if (p.success === p.total_skus) return "success";
  if (p.failed > 0) return "exception";
  return undefined;
});

const summaryText = computed(() => {
  const p = props.progress;
  if (!p) return "";
  return `已完成 ${p.finished}/${p.total_skus}`;
});
</script>

<style scoped>
.gen-progress-panel {
  margin-bottom: 16px;
  padding: 16px 18px;
  border-radius: 8px;
  background: linear-gradient(135deg, #f0fdfa 0%, #ecfeff 100%);
  border: 1px solid #99f6e4;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 12px;
}

.panel-head-text strong {
  font-size: 15px;
  color: #0f766e;
}

.panel-sub {
  margin: 4px 0 0;
  font-size: 13px;
  color: #64748b;
  line-height: 1.45;
}

.panel-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 10px;
  font-size: 13px;
  color: #64748b;
}

.panel-stats .ok {
  color: #16a34a;
}
.panel-stats .fail {
  color: #dc2626;
}
.panel-stats .run {
  color: #0891b2;
}
.panel-stats .wait {
  color: #d97706;
}

.gen-spin {
  color: #0d9488;
  flex-shrink: 0;
  margin-top: 2px;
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
