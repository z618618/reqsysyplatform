<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2>用户管理</h2>
        <el-button type="primary" icon="Plus" @click="openAddDialog">新增用户</el-button>
    </div>

    <el-card>
        <div style="margin-bottom: 20px; display: flex; gap: 10px;">
            <el-input 
                v-model="searchKeyword" 
                placeholder="搜索用户名或邮箱..." 
                style="width: 300px;" 
                clearable 
                @keyup.enter="handleSearch"
                @clear="handleSearch"
            >
                <template #append>
                    <el-button icon="Search" @click="handleSearch" />
                </template>
            </el-input>
        </div>

        <el-table :data="users" style="width: 100%" v-loading="loading">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="username" label="用户名" />
            <el-table-column prop="email" label="邮箱" />
            <el-table-column label="状态" width="100">
                <template #default="scope">
                    <el-tag :type="scope.row.is_active ? 'success' : 'danger'">
                        {{ scope.row.is_active ? '正常' : '禁用' }}
                    </el-tag>
                </template>
            </el-table-column>
            <el-table-column label="操作" width="280">
                <template #default="scope">
                    <el-button 
                        size="small" 
                        type="primary" 
                        link
                        @click="openEditDialog(scope.row)"
                    >
                        编辑
                    </el-button>
                    <el-button 
                        size="small" 
                        type="warning"
                        link
                        @click="openResetDialog(scope.row)"
                    >
                        重置密码
                    </el-button>
                    <el-button 
                        size="small" 
                        :type="scope.row.is_active ? 'danger' : 'success'"
                        link
                        @click="toggleStatus(scope.row)"
                    >
                        {{ scope.row.is_active ? '禁用' : '启用' }}
                    </el-button>
                    <el-button 
                        size="small" 
                        type="danger"
                        link
                        @click="handleDelete(scope.row)"
                        v-if="scope.row.id !== currentUserId"
                    >
                        删除
                    </el-button>
                </template>
            </el-table-column>
        </el-table>

        <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
            <el-pagination
                v-model:current-page="currentPage"
                v-model:page-size="pageSize"
                :page-sizes="[10, 20, 50, 100]"
                layout="total, sizes, prev, pager, next, jumper"
                :total="total"
                @size-change="handleSizeChange"
                @current-change="handleCurrentChange"
            />
        </div>
    </el-card>

    <!-- 用户编辑/新增对话框 -->
    <el-dialog v-model="userDialogVisible" :title="isEdit ? '编辑用户' : '新增用户'" width="450px">
        <el-form :model="userForm" label-width="80px">
            <el-form-item label="用户名">
                <el-input v-model="userForm.username" :disabled="isEdit" />
            </el-form-item>
            <el-form-item label="邮箱">
                <el-input v-model="userForm.email" />
            </el-form-item>
            <el-form-item label="密码" v-if="!isEdit">
                <el-input v-model="userForm.password" type="password" show-password />
            </el-form-item>
            <el-form-item label="状态" v-if="isEdit">
                <el-switch v-model="userForm.is_active" />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="userDialogVisible = false">取消</el-button>
                <el-button type="primary" @click="handleUserSubmit" :loading="submitting">确认</el-button>
            </span>
        </template>
    </el-dialog>

    <!-- 重置密码对话框 -->
    <el-dialog v-model="resetDialogVisible" title="重置密码" width="400px">
        <el-form :model="resetForm">
            <el-form-item label="新密码">
                <el-input v-model="resetForm.password" type="password" show-password />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="resetDialogVisible = false">取消</el-button>
                <el-button type="primary" @click="handleResetPassword" :loading="resetting">确认</el-button>
            </span>
        </template>
    </el-dialog>
  </div>
</template>

<script>
const { ref, reactive, onMounted } = Vue;

export default {
    setup() {
        const users = ref([]);
        const loading = ref(false);
        const total = ref(0);
        const currentPage = ref(1);
        const pageSize = ref(10);
        const searchKeyword = ref('');
        const currentUserId = ref(null);

        // 用户表单相关
        const userDialogVisible = ref(false);
        const isEdit = ref(false);
        const submitting = ref(false);
        const userForm = reactive({
            id: null,
            username: '',
            email: '',
            password: '',
            is_active: true
        });

        // 重置密码相关
        const resetDialogVisible = ref(false);
        const resetting = ref(false);
        const resetForm = reactive({
            userId: null,
            password: ''
        });

        const fetchCurrentUser = async () => {
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/auth/me', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                currentUserId.value = res.data.id;
            } catch (e) {}
        };

        const fetchUsers = async () => {
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const skip = (currentPage.value - 1) * pageSize.value;
                const res = await axios.get('/api/v1/auth/users', {
                    params: {
                        skip: skip,
                        limit: pageSize.value,
                        keyword: searchKeyword.value
                    },
                    headers: { Authorization: `Bearer ${token}` }
                });
                users.value = res.data.items;
                total.value = res.data.total;
            } catch (e) {
                ElementPlus.ElMessage.error('获取用户列表失败');
            } finally {
                loading.value = false;
            }
        };

        const handleSearch = () => {
            currentPage.value = 1;
            fetchUsers();
        };

        const handleSizeChange = (val) => {
            pageSize.value = val;
            fetchUsers();
        };

        const handleCurrentChange = (val) => {
            currentPage.value = val;
            fetchUsers();
        };

        const openAddDialog = () => {
            isEdit.value = false;
            userForm.id = null;
            userForm.username = '';
            userForm.email = '';
            userForm.password = '';
            userForm.is_active = true;
            userDialogVisible.value = true;
        };

        const openEditDialog = (user) => {
            isEdit.value = true;
            userForm.id = user.id;
            userForm.username = user.username;
            userForm.email = user.email;
            userForm.is_active = user.is_active;
            userDialogVisible.value = true;
        };

        const handleUserSubmit = async () => {
            if (!userForm.username) {
                return ElementPlus.ElMessage.warning('请输入用户名');
            }
            if (!isEdit.value && !userForm.password) {
                return ElementPlus.ElMessage.warning('请输入初始密码');
            }

            submitting.value = true;
            try {
                const token = localStorage.getItem('token');
                if (isEdit.value) {
                    await axios.put(`/api/v1/auth/users/${userForm.id}`, {
                        email: userForm.email,
                        is_active: userForm.is_active
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('更新成功');
                } else {
                    await axios.post('/api/v1/auth/register', {
                        username: userForm.username,
                        email: userForm.email,
                        password: userForm.password
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('创建成功');
                }
                userDialogVisible.value = false;
                fetchUsers();
            } catch (e) {
                ElementPlus.ElMessage.error(e.response?.data?.detail || '操作失败');
            } finally {
                submitting.value = false;
            }
        };

        const toggleStatus = async (user) => {
            try {
                const token = localStorage.getItem('token');
                await axios.put(`/api/v1/auth/users/${user.id}`, {
                    is_active: !user.is_active
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                user.is_active = !user.is_active;
                ElementPlus.ElMessage.success('状态更新成功');
            } catch (e) {
                ElementPlus.ElMessage.error('更新失败');
            }
        };

        const handleDelete = async (user) => {
            try {
                await ElementPlus.ElMessageBox.confirm(`确定要删除用户 ${user.username} 吗？`, '警告', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                });
                
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/auth/users/${user.id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                fetchUsers();
            } catch (e) {
                if (e !== 'cancel') {
                    ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

        const openResetDialog = (user) => {
            resetForm.userId = user.id;
            resetForm.password = '';
            resetDialogVisible.value = true;
        };

        const handleResetPassword = async () => {
            if (!resetForm.password) {
                return ElementPlus.ElMessage.warning('请输入新密码');
            }
            resetting.value = true;
            try {
                const token = localStorage.getItem('token');
                await axios.put(`/api/v1/auth/users/${resetForm.userId}`, {
                    password: resetForm.password
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('密码重置成功');
                resetDialogVisible.value = false;
            } catch (e) {
                ElementPlus.ElMessage.error('密码重置失败');
            } finally {
                resetting.value = false;
            }
        };

        onMounted(() => {
            fetchCurrentUser();
            fetchUsers();
        });

        return {
            users,
            loading,
            total,
            currentPage,
            pageSize,
            searchKeyword,
            currentUserId,
            userDialogVisible,
            isEdit,
            submitting,
            userForm,
            resetDialogVisible,
            resetting,
            resetForm,
            handleSearch,
            handleSizeChange,
            handleCurrentChange,
            openAddDialog,
            openEditDialog,
            handleUserSubmit,
            toggleStatus,
            handleDelete,
            openResetDialog,
            handleResetPassword
        };
    }
}
</script>
