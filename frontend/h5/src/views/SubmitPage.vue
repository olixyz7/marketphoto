<template>
  <div class="page">
    <header class="page-header">
      <div class="top-bar">
        <span class="user">{{ profile?.name }}（{{ profile?.employee_no }}）</span>
        <van-button size="mini" plain hairline class="logout-btn" @click="onLogout">退出</van-button>
      </div>
      <h1>超市拍品电商图</h1>
      <p>选择门店与类目，提交商品实拍</p>
    </header>

    <div class="section">
      <van-cell-group inset>
        <van-field label="门店" readonly is-link @click="showStore = true">
          <template #input>
            <span :style="{ color: currentStoreName ? '#111' : '#969799' }">
              {{ currentStoreName || "请选择门店" }}
            </span>
          </template>
        </van-field>
        <van-field label="类目" readonly is-link @click="showCategory = true">
          <template #input>
            <span :style="{ color: categoryName ? '#111' : '#969799' }">
              {{ categoryName || "请选择产品类目" }}
            </span>
          </template>
        </van-field>
      </van-cell-group>
    </div>

    <div class="section">
      <van-button
        v-if="categoryId"
        block
        type="primary"
        plain
        icon="plus"
        :disabled="skus.length >= 10"
        @click="addSku"
      >
        添加 SKU
      </van-button>
      <p v-if="!categoryId" class="hint">请先选择类目后再添加 SKU</p>
    </div>

    <div v-for="(sku, index) in skus" :key="sku.key" class="section sku-card">
      <div class="sku-card-title">
        <span>SKU {{ index + 1 }}</span>
        <van-button size="mini" type="danger" plain @click="removeSku(index)">删除</van-button>
      </div>
      <van-field v-model="sku.name" label="商品名称" placeholder="必填" required />
      <van-field v-model="sku.size" label="尺寸" placeholder="如 500ml / 1kg" required />
      <van-field v-model="sku.price" label="价格" type="number" placeholder="必填" required />
      <div class="upload-row">
        <van-uploader
          v-model="sku.fileList"
          :max-count="3"
          :after-read="(file) => onAfterRead(file, sku)"
          :before-delete="() => true"
          accept="image/*"
        />
        <p class="upload-tip">实拍图 1-3 张</p>
      </div>
    </div>

    <div class="footer-bar">
      <p class="footer-tip">当前 SKU：{{ skus.length }}/10</p>
      <van-button type="primary" block :loading="submitting" @click="onSubmit">
        提交本类目商品
      </van-button>
    </div>

    <van-popup v-model:show="showStore" position="bottom" round>
      <van-picker
        title="选择门店"
        :columns="storeColumns"
        @confirm="onStoreConfirm"
        @cancel="showStore = false"
      />
    </van-popup>

    <van-popup v-model:show="showCategory" position="bottom" round>
      <van-picker
        title="选择类目"
        :columns="categoryColumns"
        @confirm="onCategoryConfirm"
        @cancel="showCategory = false"
      />
    </van-popup>
  </div>
</template>

<script setup>
defineOptions({ name: "SubmitPage" });

import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { showConfirmDialog, showFailToast, showLoadingToast, closeToast } from "vant";
import {
  clearSession,
  employeeLogout,
  fetchCategories,
  fetchMe,
  getStoredProfile,
  setDefaultStore,
  submitApplication,
  uploadImage,
} from "../api";

const router = useRouter();
const profile = ref(getStoredProfile());
const categories = ref([]);
const categoryId = ref(null);
const categoryName = ref("");
const showCategory = ref(false);
const showStore = ref(false);
const categoryColumns = ref([]);
const storeColumns = ref([]);
const storeId = ref(null);
const skus = ref([]);
const submitting = ref(false);
let skuKey = 1;

const currentStoreName = computed(() => {
  const s = profile.value?.stores?.find((x) => x.id === storeId.value);
  return s?.name || "";
});

const createSku = () => ({
  key: skuKey++,
  name: "",
  size: "",
  price: "",
  fileList: [],
  images: [],
});

async function initProfile() {
  try {
    profile.value = await fetchMe();
    localStorage.setItem("employee_profile", JSON.stringify(profile.value));
    storeId.value = profile.value.default_store_id;
    storeColumns.value = (profile.value.stores || []).map((s) => ({
      text: s.name,
      value: s.id,
    }));
    if (!storeId.value && profile.value.stores?.length) {
      storeId.value = profile.value.stores[0].id;
    }
  } catch (e) {
    showFailToast(e.message || "加载员工信息失败");
  }
}

onMounted(async () => {
  await initProfile();
  try {
    categories.value = await fetchCategories();
    categoryColumns.value = categories.value.map((c) => ({ text: c.name, value: c.id }));
  } catch (e) {
    showFailToast(e.message || "加载类目失败");
  }
});

async function onStoreConfirm({ selectedOptions }) {
  const opt = selectedOptions[0];
  storeId.value = opt.value;
  showStore.value = false;
  try {
    await setDefaultStore(opt.value);
    await initProfile();
  } catch (e) {
    showFailToast(e.message || "切换门店失败");
  }
}

function onCategoryConfirm({ selectedOptions }) {
  const opt = selectedOptions[0];
  categoryId.value = opt.value;
  categoryName.value = opt.text;
  showCategory.value = false;
  if (!skus.value.length) addSku();
}

function addSku() {
  if (skus.value.length >= 10) return;
  skus.value.push(createSku());
}

function removeSku(index) {
  skus.value.splice(index, 1);
}

async function onAfterRead(file, sku) {
  const items = Array.isArray(file) ? file : [file];
  for (const item of items) {
    item.status = "uploading";
    item.message = "上传中";
    try {
      const data = await uploadImage(item.file);
      item.status = "done";
      item.message = "";
      sku.images.push({
        storage_key: data.storage_key,
        image_url: data.image_url,
        is_primary: sku.images.length === 0,
      });
    } catch (e) {
      item.status = "failed";
      item.message = "失败";
      showFailToast(e.message || "上传失败");
    }
  }
}

function validate() {
  if (!storeId.value) {
    showFailToast("请选择门店");
    return false;
  }
  if (!categoryId.value) {
    showFailToast("请选择类目");
    return false;
  }
  if (!skus.value.length) {
    showFailToast("请至少添加 1 个 SKU");
    return false;
  }
  for (let i = 0; i < skus.value.length; i++) {
    const s = skus.value[i];
    if (!s.name.trim()) {
      showFailToast(`SKU ${i + 1}：请填写商品名称`);
      return false;
    }
    if (!s.size.trim()) {
      showFailToast(`SKU ${i + 1}：请填写尺寸`);
      return false;
    }
    if (!s.price) {
      showFailToast(`SKU ${i + 1}：请填写价格`);
      return false;
    }
    if (!s.images.length) {
      showFailToast(`SKU ${i + 1}：请上传 1-3 张实拍图`);
      return false;
    }
  }
  return true;
}

async function onSubmit() {
  if (!validate()) return;
  submitting.value = true;
  showLoadingToast({ message: "提交中...", forbidClick: true });
  try {
    const payload = {
      category_id: categoryId.value,
      store_id: storeId.value,
      skus: skus.value.map((s, idx) => ({
        name: s.name.trim(),
        size: s.size.trim(),
        price: String(s.price),
        sort_order: idx,
        images: s.images,
      })),
    };
    const data = await submitApplication(payload);
    closeToast();
    router.push({
      name: "success",
      query: { category: data.category_name, count: data.sku_count },
    });
  } catch (e) {
    closeToast();
    showFailToast(e.message || "提交失败");
  } finally {
    submitting.value = false;
  }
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
</script>

<style scoped>
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 13px;
}
.user {
  color: #0f766e;
  font-weight: 500;
}
.logout-btn {
  color: #fff !important;
  border-color: rgba(255, 255, 255, 0.65) !important;
}
.hint {
  text-align: center;
  color: #9ca3af;
  font-size: 13px;
  margin: 8px 0;
}
.upload-row {
  padding: 8px 16px 12px;
}
.upload-tip {
  margin: 4px 0 0;
  font-size: 12px;
  color: #9ca3af;
}
</style>
