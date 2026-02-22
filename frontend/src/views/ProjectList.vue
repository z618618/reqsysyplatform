<template>
  <div>
    <div style="margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center;">
        <h2>项目管理</h2>
        <div style="display: flex; gap: 10px;">
            <el-input
                v-model="searchKeyword"
                placeholder="搜索项目名称"
                style="width: 250px"
                clearable
                @clear="handleSearch"
                @keyup.enter="handleSearch"
            >
                <template #append>
                    <el-button icon="Search" @click="handleSearch" />
                </template>
            </el-input>
            <el-button type="primary" icon="Plus" @click="openCreateDialog">新建项目</el-button>
        </div>
    </div>
    
    <el-card>
        <el-table :data="projects" style="width: 100%" v-loading="loading" stripe border>
            <el-table-column prop="id" label="ID" width="80" sortable />
            <el-table-column prop="name" label="项目名称" min-width="200" />
            <el-table-column prop="description" label="描述" min-width="300" show-overflow-tooltip />
            <el-table-column prop="created_at" label="创建时间" width="180">
                 <template #default="scope">
                    {{ $formatDate(scope.row.created_at) }}
                </template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
                <template #default="scope">
                    <el-button type="primary" link @click="openEditDialog(scope.row)">
                        修改
                    </el-button>
                    <el-popconfirm title="确定要删除这个项目吗？" @confirm="deleteProject(scope.row.id)">
                        <template #reference>
                            <el-button type="danger" link>删除</el-button>
                        </template>
                    </el-popconfirm>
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

    <!-- Create/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '修改项目' : '新建项目'" width="40%">
        <el-form :model="form" label-position="top">
            <el-form-item label="项目名称" required>
                <el-input v-model="form.name" placeholder="例如：电商平台二期" />
            </el-form-item>
            <el-form-item label="项目描述">
                <el-input 
                    v-model="form.description" 
                    type="textarea" 
                    :rows="4" 
                    placeholder="简要描述项目背景..." 
                />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="dialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitProject" :loading="submitting">确定</el-button>
            </span>
        </template>
    </el-dialog>
  </div>
</template>
<script>
const { ref, reactive, onMounted } = Vue;

export default {
    setup() {
        const projects = ref([]);
        const loading = ref(false);
        const dialogVisible = ref(false);
        const submitting = ref(false);
        const isEdit = ref(false);
        const form = reactive({ id: null, name: '', description: '' });

        // 分页与搜索
        const searchKeyword = ref('');
        const currentPage = ref(1);
        const pageSize = ref(10);
        const total = ref(0);

        const fetchProjects = async () => {
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/projects/', {
                    params: {
                        skip: (currentPage.value - 1) * pageSize.value,
                        limit: pageSize.value,
                        keyword: searchKeyword.value
                    },
                    headers: { Authorization: `Bearer ${token}` }
                });
                projects.value = res.data;
                // 注意：由于后端 read_projects 目前直接返回列表，没有返回 total，
                // 暂时用返回的数量更新 total，实际项目中建议后端返回 {items: [], total: 0}
                if (res.data.length < pageSize.value && currentPage.value === 1) {
                    total.value = res.data.length;
                } else if (res.data.length === 0 && currentPage.value > 1) {
                    total.value = (currentPage.value - 1) * pageSize.value;
                } else {
                    // 如果刚好等于 pageSize，我们无法确定后面是否还有，简单处理
                    total.value = currentPage.value * pageSize.value + (res.data.length === pageSize.value ? 1 : 0);
                }
                
                // 优化：如果返回列表长度小于 pageSize，则 total 就是当前已有的总量
                if (res.data.length < pageSize.value) {
                    total.value = (currentPage.value - 1) * pageSize.value + res.data.length;
                }
            } catch (e) {
                if (e.response && e.response.status === 404) {
                    projects.value = [];
                    total.value = 0;
                } else {
                    console.error('Failed to fetch projects:', e);
                    ElementPlus.ElMessage.error('加载项目列表失败');
                }
            } finally {
                loading.value = false;
            }
        };

        const handleSearch = () => {
            currentPage.value = 1;
            fetchProjects();
        };

        const handleSizeChange = (val) => {
            pageSize.value = val;
            fetchProjects();
        };

        const handleCurrentChange = (val) => {
            currentPage.value = val;
            fetchProjects();
        };

        const openCreateDialog = () => {
            isEdit.value = false;
            form.id = null;
            form.name = '';
            form.description = '';
            dialogVisible.value = true;
        };

        const openEditDialog = (row) => {
            isEdit.value = true;
            form.id = row.id;
            form.name = row.name;
            form.description = row.description;
            dialogVisible.value = true;
        };

        const submitProject = async () => {
            if(!form.name) {
                ElementPlus.ElMessage.warning('请填写项目名称');
                return;
            }
            submitting.value = true;
            try {
                const token = localStorage.getItem('token');
                if (isEdit.value) {
                    await axios.put(`/api/v1/projects/${form.id}`, {
                        name: form.name,
                        description: form.description
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('修改成功');
                } else {
                    await axios.post('/api/v1/projects/', {
                        name: form.name,
                        description: form.description
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('创建成功');
                }
                dialogVisible.value = false;
                fetchProjects();
            } catch (e) {
                ElementPlus.ElMessage.error(isEdit.value ? '修改失败' : '创建失败');
            } finally {
                submitting.value = false;
            }
        };

        const deleteProject = async (id) => {
            try {
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/projects/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                fetchProjects();
            } catch (e) {
                // Handle specific error message from backend
                if (e.response && e.response.data && e.response.data.detail) {
                     ElementPlus.ElMessage.error(e.response.data.detail);
                } else {
                     ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

        onMounted(fetchProjects);

        return {
            projects,
            loading,
            dialogVisible,
            submitting,
            isEdit,
            form,
            searchKeyword,
            currentPage,
            pageSize,
            total,
            fetchProjects,
            handleSearch,
            handleSizeChange,
            handleCurrentChange,
            openCreateDialog,
            openEditDialog,
            submitProject,
            deleteProject
        };
    }
}
</script>