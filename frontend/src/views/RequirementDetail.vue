<template>
  <div>
    <el-page-header @back="$router.go(-1)" :content="requirement.id ? `${requirement.project_name || '未指定项目'} / ${requirement.title}` : '需求详情'" style="margin-bottom: 20px;" />
    
    <el-tabs v-model="activeTab" type="border-card">
        <!-- Tab 1: Original Requirement -->
        <el-tab-pane label="原始需求" name="original">
            <div style="margin-bottom: 15px; display: flex; justify-content: space-between; align-items: center;">
                <el-tag :type="getStatusType(requirement.status)">{{ getStatusLabel(requirement.status) }}</el-tag>
                <el-button type="primary" :loading="analyzing" @click="analyzeRequirement" :disabled="requirement.status === 'ANALYZING'">
                    {{ requirement.status === 'DRAFT' ? '开始 AI 智能分析' : '重新 AI 分析' }}
                </el-button>
            </div>
            <div style="white-space: pre-wrap; height: calc(100vh - 220px); overflow-y: auto; border: 1px solid #ebeef5; padding: 15px; border-radius: 4px; background-color: #fafafa; line-height: 1.6; font-size: 14px; color: #303133;">{{ requirement.content }}</div>
        </el-tab-pane>
        
        <!-- Tab 2: Pending Items -->
        <el-tab-pane name="pending">
            <template #label>
                <span>待采纳 <el-badge :value="pendingTotal" :hidden="pendingTotal === 0" class="item" /></span>
            </template>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <el-input 
                        v-model="pendingSearchKeyword" 
                        placeholder="搜索内容..." 
                        style="width: 250px" 
                        @keyup.enter="fetchPendingItems"
                        clearable
                        @clear="fetchPendingItems"
                    >
                        <template #append>
                            <el-button icon="Search" @click="fetchPendingItems" />
                        </template>
                    </el-input>
                    <el-button type="success" icon="Check" :disabled="selectedPendingIds.length === 0" @click="batchAccept">批量采纳</el-button>
                </div>
                <div>
                    <el-button type="primary" icon="Plus" @click="openCreateItemDialog">新增需求点</el-button>
                </div>
            </div>
            
            <el-table :data="pendingItems" style="width: 100%" border stripe height="calc(100vh - 280px)" v-loading="loading || analyzing" @selection-change="handlePendingSelectionChange">
                <el-table-column type="selection" width="55" />
                <el-table-column prop="id" label="ID" width="70" sortable />
                <el-table-column prop="content" label="需求点内容" min-width="200" />
                <el-table-column prop="type" label="类型" width="100" />
                <el-table-column prop="source" label="来源" width="100">
                    <template #default="scope">
                        <el-tag :type="scope.row.source === 'AI' ? 'warning' : 'info'" size="small">
                            {{ scope.row.source === 'AI' ? 'AI生成' : '人工创建' }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" width="150" fixed="right">
                    <template #default="scope">
                        <el-button type="primary" link @click="acceptItem(scope.row)">采纳</el-button>
                        <el-button type="primary" link @click="openEditItemDialog(scope.row)">修改</el-button>
                        <el-button type="danger" link @click="deleteItem(scope.row.id)">删除</el-button>
                    </template>
                </el-table-column>
            </el-table>

            <div style="margin-top: 15px; display: flex; justify-content: flex-end;">
                <el-pagination
                    v-model:current-page="pendingPage"
                    v-model:page-size="pendingPageSize"
                    :page-sizes="[10, 20, 50, 100]"
                    layout="total, sizes, prev, pager, next, jumper"
                    :total="pendingTotal"
                    @size-change="fetchPendingItems"
                    @current-change="fetchPendingItems"
                />
            </div>
        </el-tab-pane>

        <!-- Tab 3: Accepted Items -->
        <el-tab-pane name="accepted">
            <template #label>
                <span>已采纳 <el-badge :value="acceptedTotal" :hidden="acceptedTotal === 0" type="success" class="item" /></span>
            </template>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <el-input 
                        v-model="acceptedSearchKeyword" 
                        placeholder="搜索内容..." 
                        style="width: 250px" 
                        @keyup.enter="fetchAcceptedItems"
                        clearable
                        @clear="fetchAcceptedItems"
                    >
                        <template #append>
                            <el-button icon="Search" @click="fetchAcceptedItems" />
                        </template>
                    </el-input>
                    <el-button type="warning" icon="MagicStick" :disabled="acceptedTotal === 0" @click="analyzeTestPoints">
                        {{ selectedAcceptedIds.length > 0 ? `AI 智能分析选中的 ${selectedAcceptedIds.length} 个测试点` : 'AI 智能分析所有测试点' }}
                    </el-button>
                </div>
                <div>
                    <el-button type="success" icon="Download" @click="exportItems" :disabled="acceptedTotal === 0">导出 Excel</el-button>
                </div>
            </div>
            
            <el-table :data="acceptedItems" style="width: 100%" border stripe height="calc(100vh - 280px)" v-loading="loading" @selection-change="handleAcceptedSelectionChange">
                <el-table-column type="selection" width="55" />
                <el-table-column prop="id" label="ID" width="70" sortable />
                <el-table-column prop="content" label="需求点内容" min-width="200" />
                <el-table-column prop="type" label="类型" width="100" />
                <el-table-column prop="source" label="来源" width="100">
                    <template #default="scope">
                        <el-tag :type="scope.row.source === 'AI' ? 'warning' : 'info'" size="small">
                            {{ scope.row.source === 'AI' ? 'AI生成' : '人工创建' }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column label="操作" width="120" fixed="right">
                    <template #default="scope">
                        <el-button type="warning" link @click="rejectItem(scope.row)">撤回</el-button>
                        <el-button type="primary" link @click="openEditItemDialog(scope.row)">修改</el-button>
                        <el-button type="danger" link @click="deleteItem(scope.row.id)">删除</el-button>
                    </template>
                </el-table-column>
            </el-table>

            <div style="margin-top: 15px; display: flex; justify-content: flex-end;">
                <el-pagination
                    v-model:current-page="acceptedPage"
                    v-model:page-size="acceptedPageSize"
                    :page-sizes="[10, 20, 50, 100]"
                    layout="total, sizes, prev, pager, next, jumper"
                    :total="acceptedTotal"
                    @size-change="fetchAcceptedItems"
                    @current-change="fetchAcceptedItems"
                />
            </div>
        </el-tab-pane>
    </el-tabs>

    <!-- Create/Edit Item Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEditItem ? '修改需求点' : '新增需求点'" width="40%">
        <el-form :model="form" label-position="top">
            <el-form-item label="需求点描述" required>
                <el-input v-model="form.content" type="textarea" :rows="4" placeholder="请输入需求点详细描述..." />
            </el-form-item>
            <el-form-item label="类型">
                <el-select v-model="form.type" style="width: 100%">
                    <el-option label="功能需求" value="功能需求" />
                    <el-option label="非功能需求" value="非功能需求" />
                    <el-option label="安全需求" value="安全需求" />
                    <el-option label="性能需求" value="性能需求" />
                </el-select>
            </el-form-item>
            <el-form-item label="潜在风险 (每行一个)">
                <el-input v-model="form.risks_text" type="textarea" :rows="3" placeholder="请输入潜在风险，多个请换行..." />
            </el-form-item>
            <el-form-item label="改进建议 (每行一个)">
                <el-input v-model="form.suggestions_text" type="textarea" :rows="3" placeholder="请输入改进建议，多个请换行..." />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="dialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitItem" :loading="submittingItem">确定</el-button>
            </span>
        </template>
    </el-dialog>
  </div>
</template>
<script>
const { ref, reactive, onMounted } = Vue;
const { useRoute, useRouter } = VueRouter;

export default {
    setup() {
        const route = useRoute();
        const router = useRouter();
        const requirement = ref({});
        const loading = ref(false);
        const analyzing = ref(false);
        const activeTab = ref('original');
        const dialogVisible = ref(false);
        const isEditItem = ref(false);
        const submittingItem = ref(false);

        // 待采纳需求点相关
        const pendingItems = ref([]);
        const pendingTotal = ref(0);
        const pendingPage = ref(1);
        const pendingPageSize = ref(10);
        const pendingSearchKeyword = ref('');
        const selectedPendingIds = ref([]);

        // 已采纳需求点相关
        const acceptedItems = ref([]);
        const acceptedTotal = ref(0);
        const acceptedPage = ref(1);
        const acceptedPageSize = ref(10);
        const acceptedSearchKeyword = ref('');
        const selectedAcceptedIds = ref([]);

        const form = reactive({ 
            id: null,
            content: '', 
            type: '功能需求',
            risks_text: '',
            suggestions_text: '',
            is_accepted: 0
        });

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

        const fetchDetail = async () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;
            
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get(`/api/v1/requirements/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                requirement.value = res.data;
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                if (e.response && e.response.status === 404) {
                    // 需求详情 404 应该提示，因为这通常是 ID 错误
                    ElementPlus.ElMessage.error('需求不存在');
                } else {
                    console.error('Failed to fetch requirement detail:', e);
                    ElementPlus.ElMessage.error('加载失败');
                }
            } finally {
                loading.value = false;
            }
        };

        const fetchPendingItems = async () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;

            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get(`/api/v1/requirements/${id}/items`, {
                    headers: { Authorization: `Bearer ${token}` },
                    params: {
                        skip: (pendingPage.value - 1) * pendingPageSize.value,
                        limit: pendingPageSize.value,
                        keyword: pendingSearchKeyword.value || undefined,
                        is_accepted: 0
                    }
                });
                pendingItems.value = res.data.items;
                pendingTotal.value = res.data.total;
            } catch (e) {
                if (e.response && e.response.status === 404) {
                    pendingItems.value = [];
                    pendingTotal.value = 0;
                } else {
                    console.error('Failed to fetch pending items:', e);
                    // 只有非 404 错误才提示
                    if (e.response) {
                        ElementPlus.ElMessage.error('加载待采纳需求点失败');
                    }
                }
            } finally {
                loading.value = false;
            }
        };

        const fetchAcceptedItems = async () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;

            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get(`/api/v1/requirements/${id}/items`, {
                    headers: { Authorization: `Bearer ${token}` },
                    params: {
                        skip: (acceptedPage.value - 1) * acceptedPageSize.value,
                        limit: acceptedPageSize.value,
                        keyword: acceptedSearchKeyword.value || undefined,
                        is_accepted: 1
                    }
                });
                acceptedItems.value = res.data.items;
                acceptedTotal.value = res.data.total;
            } catch (e) {
                if (e.response && e.response.status === 404) {
                    acceptedItems.value = [];
                    acceptedTotal.value = 0;
                } else {
                    console.error('Failed to fetch accepted items:', e);
                    // 只有非 404 错误才提示
                    if (e.response) {
                        ElementPlus.ElMessage.error('加载已采纳需求点失败');
                    }
                }
            } finally {
                loading.value = false;
            }
        };

        const handlePendingSelectionChange = (selection) => {
            selectedPendingIds.value = selection.map(item => item.id);
        };

        const handleAcceptedSelectionChange = (selection) => {
            selectedAcceptedIds.value = selection.map(item => item.id);
        };

        const acceptItem = async (row) => {
            try {
                const token = localStorage.getItem('token');
                await axios.put(`/api/v1/requirements/items/${row.id}`, {
                    ...row,
                    is_accepted: 1
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('已采纳');
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                ElementPlus.ElMessage.error('操作失败');
            }
        };

        const rejectItem = async (row) => {
            try {
                const token = localStorage.getItem('token');
                await axios.put(`/api/v1/requirements/items/${row.id}`, {
                    ...row,
                    is_accepted: 0
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('已撤回至待采纳');
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                ElementPlus.ElMessage.error('操作失败');
            }
        };

        const batchAccept = async () => {
            if (selectedPendingIds.value.length === 0) return;
            try {
                const token = localStorage.getItem('token');
                await axios.put('/api/v1/requirements/items/batch-accept', selectedPendingIds.value, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success(`成功采纳 ${selectedPendingIds.value.length} 个需求点`);
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                ElementPlus.ElMessage.error('批量操作失败');
            }
        };

        const analyzeRequirement = async () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;

            analyzing.value = true;
            activeTab.value = 'accepted';
            try {
                const token = localStorage.getItem('token');
                const res = await axios.post(`/api/v1/requirements/${id}/analyze`, {}, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                requirement.value = res.data;
                fetchDetail();
                ElementPlus.ElMessage.success('分析完成');
            } catch (e) {
                ElementPlus.ElMessage.error('分析失败: ' + (e.response?.data?.detail || e.message));
            } finally {
                analyzing.value = false;
            }
        };

        const analyzeTestPoints = async () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;

            let itemIds = selectedAcceptedIds.value;
            
            // 如果没有勾选，则分析当前已采纳列表中的所有需求点
            if (itemIds.length === 0) {
                try {
                    const token = localStorage.getItem('token');
                    // 获取所有已采纳的需求点（不分页）
                    const res = await axios.get(`/api/v1/requirements/${id}/items`, {
                        headers: { Authorization: `Bearer ${token}` },
                        params: { is_accepted: 1, limit: 1000 }
                    });
                    itemIds = res.data.items.map(item => item.id);
                } catch (e) {
                    ElementPlus.ElMessage.error('获取需求点失败');
                    return;
                }
            }

            if (itemIds.length === 0) {
                ElementPlus.ElMessage.warning('没有可分析的已采纳需求点');
                return;
            }

            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/test-design/batch-generate-points', itemIds, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('测试点分析完成');
                // 跳转到测试设计页面，并带上需求ID
                router.push({ path: '/test-design', query: { reqId: id } });
            } catch (e) {
                ElementPlus.ElMessage.error('测试点分析失败');
            } finally {
                loading.value = false;
            }
        };

        const openCreateItemDialog = () => {
            isEditItem.value = false;
            form.id = null;
            form.content = '';
            form.type = '功能需求';
            form.risks_text = '';
            form.suggestions_text = '';
            form.is_accepted = 0; // 手动新增默认进入“待采纳”
            dialogVisible.value = true;
        };

        const openEditItemDialog = (item) => {
            isEditItem.value = true;
            form.id = item.id;
            form.content = item.content;
            form.type = item.type;
            form.risks_text = (item.risks || []).join('\n');
            form.suggestions_text = (item.suggestions || []).join('\n');
            form.is_accepted = item.is_accepted; // 编辑时保留原状态
            dialogVisible.value = true;
        };

        const submitItem = async () => {
            if(!form.content) {
                ElementPlus.ElMessage.warning('请填写需求点内容');
                return;
            }
            
            submittingItem.value = true;
            try {
                const token = localStorage.getItem('token');
                const payload = {
                    content: form.content,
                    type: form.type,
                    risks: form.risks_text ? form.risks_text.split('\n').filter(t => t.trim()) : [],
                    suggestions: form.suggestions_text ? form.suggestions_text.split('\n').filter(t => t.trim()) : [],
                    is_accepted: form.is_accepted
                };

                if (isEditItem.value) {
                    await axios.put(`/api/v1/requirements/items/${form.id}`, payload, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('修改成功');
                } else {
                    const id = route.params.id;
                    if (!id || id === 'undefined') {
                        ElementPlus.ElMessage.error('无法确定所属需求ID');
                        return;
                    }
                    await axios.post(`/api/v1/requirements/${id}/items`, payload, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('添加成功');
                }
                
                dialogVisible.value = false;
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                ElementPlus.ElMessage.error(isEditItem.value ? '修改失败' : '添加失败');
            } finally {
                submittingItem.value = false;
            }
        };

        const deleteItem = async (itemId) => {
            try {
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/requirements/items/${itemId}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                fetchPendingItems();
                fetchAcceptedItems();
            } catch (e) {
                ElementPlus.ElMessage.error('删除失败');
            }
        };
        
        const exportItems = () => {
            const id = route.params.id;
            if (!id || id === 'undefined') return;

            const token = localStorage.getItem('token');
            axios({
                url: `/api/v1/requirements/${id}/export`,
                method: 'GET',
                responseType: 'blob',
                headers: { Authorization: `Bearer ${token}` }
            }).then((response) => {
                 const url = window.URL.createObjectURL(new Blob([response.data]));
                 const link = document.createElement('a');
                 link.href = url;
                 link.setAttribute('download', `requirement_${id}_items.xlsx`);
                 document.body.appendChild(link);
                 link.click();
            });
        };

        onMounted(fetchDetail);

        return { 
            requirement, loading, analyzing, activeTab, dialogVisible, form, 
            isEditItem, submittingItem, 
            pendingItems, pendingTotal, pendingPage, pendingPageSize, pendingSearchKeyword, selectedPendingIds,
            acceptedItems, acceptedTotal, acceptedPage, acceptedPageSize, acceptedSearchKeyword, selectedAcceptedIds,
            getStatusType, getStatusLabel, analyzeRequirement, analyzeTestPoints, openCreateItemDialog, openEditItemDialog, 
            submitItem, deleteItem, exportItems, fetchPendingItems, fetchAcceptedItems,
            handlePendingSelectionChange, handleAcceptedSelectionChange, acceptItem, rejectItem, batchAccept
        };
    }
}
</script>
