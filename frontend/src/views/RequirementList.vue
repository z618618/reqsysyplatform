<template>
  <div>
    <div style="margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
             <h2>需求管理</h2>
             <div>
                <span style="margin-right: 10px; font-weight: bold; color: #606266;">项目筛选:</span>
                <el-select 
                    v-model="currentProjectIds" 
                    placeholder="请选择项目 (多选)" 
                    style="width: 300px; margin-right: 20px;" 
                    multiple
                    collapse-tags
                    clearable
                    @change="handleProjectChange"
                >
                    <el-option
                        v-for="item in projects"
                        :key="item.id"
                        :label="item.name"
                        :value="item.id"
                    />
                </el-select>
             </div>
        </div>
        
        <div style="display: flex; justify-content: space-between; align-items: center;">
             <div style="font-size: 14px; color: #606266;">
                共找到 <span style="font-weight: bold; color: #409EFF;">{{ total }}</span> 条需求
             </div>
             <div>
                <el-input v-model="searchKeyword" placeholder="搜索需求 ID、标题或内容" style="width: 200px; margin-right: 10px;" @keyup.enter="fetchRequirements" clearable @clear="fetchRequirements">
                    <template #append>
                        <el-button icon="Search" @click="fetchRequirements" />
                    </template>
                </el-input>
                <el-button type="danger" icon="Delete" :disabled="selectedIds.length === 0" @click="batchDelete">批量删除</el-button>
                <el-button type="primary" icon="Plus" @click="openCreateDialog">新建需求</el-button>
             </div>
        </div>
    </div>
    
    <el-card>
        <el-table :data="requirements" style="width: 100%" v-loading="loading" stripe @selection-change="handleSelectionChange" border>
            <el-table-column type="selection" width="55" />
            <el-table-column prop="id" label="ID" width="80" sortable />
            <el-table-column prop="project_name" label="项目名称" width="150" sortable />
            <el-table-column prop="title" label="标题" min-width="200" />
            <el-table-column prop="status" label="状态" width="150">
                <template #default="scope">
                    <el-tag :type="getStatusType(scope.row.status)">{{ getStatusLabel(scope.row.status) }}</el-tag>
                </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180">
                 <template #default="scope">
                    {{ $formatDate(scope.row.created_at) }}
                </template>
            </el-table-column>
            <el-table-column label="操作" width="250" fixed="right">
                <template #default="scope">
                    <el-button type="primary" link @click="$router.push(`/requirements/${scope.row.id}`)">
                        详情/分析
                    </el-button>
                    <el-button type="primary" link @click="openEditDialog(scope.row)">
                        修改
                    </el-button>
                    <el-popconfirm title="确定要删除这个需求吗？" @confirm="deleteRequirement(scope.row.id)">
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
                @size-change="fetchRequirements"
                @current-change="fetchRequirements"
            />
        </div>
    </el-card>

    <!-- Create/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '修改需求' : '新建需求'" width="50%">
        <el-form :model="form" label-position="top">
            <el-form-item label="所属项目" required v-if="!isEdit">
                <el-select v-model="form.project_id" placeholder="请选择项目" style="width: 100%;" filterable clearable>
                    <el-option
                        v-for="item in projects"
                        :key="item.id"
                        :label="item.name"
                        :value="item.id"
                    />
                </el-select>
            </el-form-item>
            <el-form-item label="需求标题" required>
                <el-input v-model="form.title" placeholder="例如：用户登录功能需求" clearable />
            </el-form-item>
            <el-form-item label="需求内容" required>
                <el-input 
                    v-model="form.content" 
                    type="textarea" 
                    :rows="15" 
                    placeholder="在此直接输入需求文本，或粘贴 Word/PDF 中的内容..." 
                />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="dialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitRequirement" :loading="submitting">确定</el-button>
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
        const currentProjectIds = ref([]);
        const requirements = ref([]);
        const loading = ref(false);
        const dialogVisible = ref(false);
        const submitting = ref(false);
        const isEdit = ref(false);
        const form = reactive({ id: null, title: '', content: '', project_id: null });
        
        // Pagination & Search
        const currentPage = ref(1);
        const pageSize = ref(10);
        const total = ref(0);
        const searchKeyword = ref('');
        const selectedIds = ref([]);

        const getStatusLabel = (status) => {
            const map = {
                'DRAFT': '未评审',
                'ANALYZING': '评审中',
                'REVIEW_PENDING': '待评审',
                'CONFIRMED': '已评审'
            };
            return map[status] || status;
        };

        const getStatusType = (status) => {
            const map = {
                'DRAFT': 'info',
                'ANALYZING': 'warning',
                'REVIEW_PENDING': 'danger',
                'CONFIRMED': 'success'
            };
            return map[status] || '';
        };

        const fetchProjects = async () => {
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/projects/', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                projects.value = res.data;
                // Default to all projects
                fetchRequirements();
            } catch (e) {
                ElementPlus.ElMessage.error('加载项目列表失败');
            }
        };

        const handleProjectChange = () => {
            currentPage.value = 1;
            fetchRequirements();
        };

        const fetchRequirements = async () => {
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const skip = (currentPage.value - 1) * pageSize.value;
                const params = {
                    project_id: currentProjectIds.value.length > 0 ? currentProjectIds.value.join(',') : undefined,
                    skip: skip,
                    limit: pageSize.value,
                    keyword: searchKeyword.value || undefined
                };
                
                const res = await axios.get('/api/v1/requirements/', {
                    headers: { Authorization: `Bearer ${token}` },
                    params: params
                });
                if (res.data && res.data.items) {
                    requirements.value = res.data.items;
                    total.value = res.data.total;
                } else {
                    requirements.value = [];
                    total.value = 0;
                }
            } catch (e) {
                // 如果是 404，通常意味着没有数据（某些 API 设计如此）
                // 或者是项目不存在，这里我们选择不提示错误，只显示空列表
                if (e.response && e.response.status === 404) {
                    requirements.value = [];
                    total.value = 0;
                } else {
                    // 只有在真正的错误（如 500, 403, 401 等）时才提示
                    // 且如果用户已经手动触发了加载（如点击搜索），则提示
                    console.error('Failed to fetch requirements:', e);
                    if (e.response && e.response.status !== 404) {
                        ElementPlus.ElMessage.error('加载需求失败: ' + (e.response.data?.detail || '服务器错误'));
                    } else if (!e.response) {
                        ElementPlus.ElMessage.error('网络错误，请检查网络连接');
                    }
                }
            } finally {
                loading.value = false;
            }
        };

        const handleSelectionChange = (selection) => {
            selectedIds.value = selection.map(item => item.id);
        };

        const openCreateDialog = () => {
            isEdit.value = false;
            form.id = null;
            form.title = '';
            form.content = '';
            // 如果筛选中只选了一个项目，则默认选中该项目
            if (currentProjectIds.value.length === 1) {
                form.project_id = currentProjectIds.value[0];
            } else {
                form.project_id = null;
            }
            dialogVisible.value = true;
        };

        const openEditDialog = (row) => {
            isEdit.value = true;
            form.id = row.id;
            form.title = row.title;
            form.content = row.content;
            form.project_id = row.project_id;
            dialogVisible.value = true;
        };

        const submitRequirement = async () => {
            if(!form.title || !form.content || (!isEdit.value && !form.project_id)) {
                ElementPlus.ElMessage.warning('请填写完整信息（包括所属项目）');
                return;
            }
            submitting.value = true;
            try {
                const token = localStorage.getItem('token');
                if (isEdit.value) {
                    await axios.put(`/api/v1/requirements/${form.id}`, {
                        title: form.title,
                        content: form.content
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('修改成功');
                } else {
                    await axios.post('/api/v1/requirements/', {
                        title: form.title,
                        content: form.content,
                        project_id: form.project_id
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('创建成功');
                }
                dialogVisible.value = false;
                fetchRequirements();
            } catch (e) {
                ElementPlus.ElMessage.error(isEdit.value ? '修改失败' : '创建失败');
            } finally {
                submitting.value = false;
            }
        };

        const deleteRequirement = async (id) => {
            try {
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/requirements/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                fetchRequirements();
            } catch (e) {
                ElementPlus.ElMessage.error('删除失败');
            }
        };

        const batchDelete = async () => {
            try {
                await ElementPlus.ElMessageBox.confirm(
                    `确定要删除选中的 ${selectedIds.value.length} 个需求吗？`,
                    '批量删除',
                    { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
                );
                
                const token = localStorage.getItem('token');
                await axios.delete('/api/v1/requirements/', {
                    headers: { Authorization: `Bearer ${token}` },
                    data: selectedIds.value // Send IDs in body
                });
                ElementPlus.ElMessage.success('批量删除成功');
                selectedIds.value = []; // Clear selection
                fetchRequirements();
            } catch (e) {
                if (e !== 'cancel') {
                     ElementPlus.ElMessage.error('批量删除失败');
                }
            }
        };

        onMounted(() => {
            fetchProjects();
        });

        return { 
            projects, currentProjectIds, handleProjectChange,
            requirements, loading, dialogVisible, submitting, form, isEdit,
            currentPage, pageSize, total, searchKeyword, selectedIds,
            openCreateDialog, openEditDialog, submitRequirement, deleteRequirement, batchDelete,
            getStatusType, getStatusLabel, fetchRequirements, handleSelectionChange
        };
    }
}
</script>
