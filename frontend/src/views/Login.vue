<template>
  <div style="display: flex; justify-content: center; align-items: center; height: 100vh; background-color: #2d3a4b;">
    <el-card style="width: 400px;">
        <h2 style="text-align: center; margin-bottom: 20px;">{{ mode === 'login' ? 'AI 智能测试平台登录' : '用户注册' }}</h2>
        <el-form label-position="top">
            <el-form-item label="用户名" required>
                <el-input v-model="form.username" placeholder="请输入用户名" @keyup.enter="handleSubmit"></el-input>
            </el-form-item>
            <el-form-item label="邮箱" v-if="mode === 'register'" required>
                <el-input v-model="form.email" placeholder="请输入邮箱" @keyup.enter="handleSubmit"></el-input>
            </el-form-item>
            <el-form-item label="密码" required>
                <el-input v-model="form.password" type="password" placeholder="请输入密码" @keyup.enter="handleSubmit" show-password></el-input>
            </el-form-item>
            
            <el-button type="primary" style="width: 100%;" @click="handleSubmit" :loading="loading">
                {{ mode === 'login' ? '登录' : '注册' }}
            </el-button>
            
            <div style="margin-top: 15px; text-align: center; font-size: 14px;">
                <template v-if="mode === 'login'">
                    <span style="color: #606266;">没有账号？</span>
                    <el-link type="primary" @click="mode = 'register'" :underline="false">立即注册</el-link>
                </template>
                <template v-else>
                    <span style="color: #606266;">已有账号？</span>
                    <el-link type="primary" @click="mode = 'login'" :underline="false">返回登录</el-link>
                </template>
            </div>
        </el-form>
    </el-card>
  </div>
</template>
<script>
const { ref, reactive } = Vue;
const { useRouter } = VueRouter;

export default {
    setup() {
        const router = useRouter();
        const mode = ref('login');
        const form = reactive({ username: '', password: '', email: '' });
        const loading = ref(false);
        
        const handleSubmit = () => {
            if (mode.value === 'login') {
                handleLogin();
            } else {
                handleRegister();
            }
        };

        const handleLogin = async () => {
            if(!form.username || !form.password) {
                ElementPlus.ElMessage.warning('请输入用户名和密码');
                return;
            }
            loading.value = true;
            try {
                const formData = new FormData();
                formData.append('username', form.username);
                formData.append('password', form.password);
                
                const res = await axios.post('/api/v1/auth/login', formData);
                handleLoginSuccess(res.data);
            } catch (error) {
                console.error(error);
                if (error.response && error.response.status === 401) {
                     ElementPlus.ElMessage.error('用户名或密码错误');
                } else {
                     ElementPlus.ElMessage.error('登录失败: ' + (error.response?.data?.detail || error.message));
                }
            } finally {
                loading.value = false;
            }
        };

        const handleRegister = async () => {
             if(!form.username || !form.password || !form.email) {
                ElementPlus.ElMessage.warning('请填写完整的注册信息');
                return;
            }
            loading.value = true;
            try {
                await axios.post('/api/v1/auth/register', {
                    username: form.username,
                    email: form.email,
                    password: form.password
                });
                ElementPlus.ElMessage.success('注册成功，请登录');
                // 清空表单，保留用户名方便登录
                const savedUsername = form.username;
                form.username = savedUsername;
                form.password = '';
                form.email = '';
                mode.value = 'login';
            } catch (e) {
                console.error('Registration failed:', e);
                const detail = e.response?.data?.detail;
                if (detail) {
                    // 如果后端返回的是数组（Pydantic 422 错误），提取第一个错误信息
                    if (Array.isArray(detail)) {
                        ElementPlus.ElMessage.error('注册失败: ' + detail[0].msg);
                    } else {
                        ElementPlus.ElMessage.error('注册失败: ' + detail);
                    }
                } else {
                    ElementPlus.ElMessage.error('注册失败: ' + e.message);
                }
            } finally {
                loading.value = false;
            }
        };
        
        const handleLoginSuccess = (data) => {
            localStorage.setItem('token', data.access_token);
            ElementPlus.ElMessage.success('登录成功');
            router.push('/');
        };
        
        return { form, loading, mode, handleSubmit };
    }
}
</script>
