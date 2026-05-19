<template>
  <div class="login-page">
    <div class="login-card">
      <h1>员工登录</h1>
      <p class="sub">超市拍品电商图</p>

      <van-form @submit="onSubmit">
        <van-field
          v-model="form.employee_no"
          name="employee_no"
          label="工号"
          placeholder="请输入工号"
          :rules="[{ required: true, message: '请输入工号' }]"
        />
        <van-field
          v-model="form.password"
          type="password"
          name="password"
          label="密码"
          placeholder="请输入密码"
          :rules="[{ required: true, message: '请输入密码' }]"
        />
        <div style="margin: 24px 16px 0">
          <van-button round block type="primary" native-type="submit" :loading="loading">
            登录
          </van-button>
        </div>
      </van-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { showFailToast, showSuccessToast } from "vant";
import { employeeLogin, saveSession } from "../api";

const router = useRouter();
const loading = ref(false);
const form = reactive({ employee_no: "", password: "" });

async function onSubmit() {
  loading.value = true;
  try {
    const data = await employeeLogin({
      employee_no: form.employee_no.trim(),
      password: form.password,
    });
    saveSession(data);
    showSuccessToast("登录成功");
    router.replace({ name: "submit" });
  } catch (e) {
    showFailToast(e.message || "登录失败");
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: linear-gradient(160deg, #ecfdf5 0%, #f0f9ff 100%);
}
.login-card {
  width: 100%;
  max-width: 400px;
  background: #fff;
  border-radius: 16px;
  padding: 28px 8px 32px;
  box-shadow: 0 8px 32px rgba(15, 23, 42, 0.08);
}
h1 {
  margin: 0 16px;
  font-size: 22px;
  color: #0f766e;
}
.sub {
  margin: 8px 16px 20px;
  color: #64748b;
  font-size: 14px;
}
</style>
