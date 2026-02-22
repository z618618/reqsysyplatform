<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2>测试计划管理</h2>
        <el-button type="primary" @click="openCreateDialog" icon="Plus">新建测试计划</el-button>
    </div>

    <!-- 计划列表 -->
    <el-table :data="plans" stripe border v-loading="loadingPlans">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="title" label="计划标题" min-width="200" />
        <el-table-column prop="creator_name" label="创建者" width="120" />
        <el-table-column prop="created_at" label="创建时间" width="180">
            <template #default="scope">
                {{ $formatDate(scope.row.created_at) }}
            </template>
        </el-table-column>
        <el-table-column label="操作" width="400" fixed="right">
            <template #default="scope">
                <el-button type="primary" link @click="viewPlan(scope.row.id)" icon="View">查看</el-button>
                <el-button type="warning" link @click="editPlan(scope.row.id)" icon="Edit">修改</el-button>
                <el-button type="success" link @click="exportPlan(scope.row.id)" icon="Download">下载计划</el-button>
                <el-dropdown style="margin-left: 12px;">
                    <el-button type="info" link icon="Files">下载用例<el-icon class="el-icon--right"><arrow-down /></el-icon></el-button>
                    <template #dropdown>
                        <el-dropdown-menu>
                            <el-dropdown-item @click="exportPlanCases(scope.row.id)">Markdown 格式</el-dropdown-item>
                            <el-dropdown-item @click="exportPlanCasesExcel(scope.row.id)">Excel 格式</el-dropdown-item>
                        </el-dropdown-menu>
                    </template>
                </el-dropdown>
                <el-popconfirm title="确定删除此计划吗？" @confirm="deletePlan(scope.row.id)">
                    <template #reference>
                        <el-button type="danger" link icon="Delete">删除</el-button>
                    </template>
                </el-popconfirm>
            </template>
        </el-table-column>
    </el-table>

    <!-- 新建/编辑计划弹窗 -->
    <el-dialog 
        v-model="dialogVisible" 
        :title="isEdit ? '修改测试计划' : '新建测试计划'" 
        width="80%" 
        top="5vh"
        destroy-on-close
    >
        <el-form :model="form" label-width="100px">
            <el-form-item label="关联需求" v-if="!isEdit" required>
                <el-select 
                    v-model="selectedReqIds" 
                    placeholder="请选择需求以加载用例 (支持多选)" 
                    @change="loadCases" 
                    style="width: 100%;" 
                    filterable 
                    clearable
                    multiple
                    collapse-tags
                    collapse-tags-indicator
                >
                    <el-option v-for="req in requirements" :key="req.id" :label="req.title" :value="req.id">
                        <span>{{ req.title }}</span>
                        <span style="float: right; color: #8492a6; font-size: 12px; margin-left: 10px;">ID: {{ req.id }}</span>
                    </el-option>
                </el-select>
            </el-form-item>

            <el-form-item label="勾选用例" required>
                <div class="custom-transfer-container">
                    <!-- 可选用例部分 -->
                    <div class="transfer-section">
                        <div class="section-header">
                            <span>待选用例 ({{ availableCases.length }})</span>
                            <el-input v-model="availableSearch" placeholder="搜索待选用例" size="small" style="width: 200px;" clearable>
                                <template #prefix><el-icon><Search /></el-icon></template>
                            </el-input>
                        </div>
                        <el-table 
                            :data="filteredAvailableCases" 
                            @selection-change="val => availableSelected = val" 
                            height="350px" 
                            border 
                            stripe
                            size="small"
                        >
                            <el-table-column type="selection" width="40" align="center" />
                            <el-table-column prop="priority" label="P" width="50" align="center">
                                <template #default="scope">
                                    <el-tag size="small" :type="scope.row.priority === 'P0' ? 'danger' : 'info'">{{ scope.row.priority }}</el-tag>
                                </template>
                            </el-table-column>
                            <el-table-column prop="label" label="用例标题" show-overflow-tooltip />
                            <el-table-column label="操作" width="50" align="center">
                                <template #default="scope">
                                    <el-button type="primary" link icon="InfoFilled" @click="showCaseDetailById(scope.row.id)" />
                                </template>
                            </el-table-column>
                        </el-table>
                    </div>

                    <!-- 中间控制按钮 -->
                    <div class="transfer-action-buttons">
                        <el-button type="primary" size="small" @click="addToSelected" :disabled="availableSelected.length === 0" circle icon="ArrowRight">
                        </el-button>
                        <el-button type="warning" size="small" @click="removeFromSelected" :disabled="selectedSelected.length === 0" circle icon="ArrowLeft">
                        </el-button>
                    </div>

                    <!-- 已选用例部分 -->
                    <div class="transfer-section">
                        <div class="section-header">
                            <span>已选用例 ({{ selectedCases.length }})</span>
                            <el-input v-model="selectedSearch" placeholder="搜索已选用例" size="small" style="width: 200px;" clearable>
                                <template #prefix><el-icon><Search /></el-icon></template>
                            </el-input>
                        </div>
                        <el-table 
                            :data="filteredSelectedCases" 
                            @selection-change="val => selectedSelected = val" 
                            height="350px" 
                            border 
                            stripe
                            size="small"
                        >
                            <el-table-column type="selection" width="40" align="center" />
                            <el-table-column prop="priority" label="P" width="50" align="center">
                                <template #default="scope">
                                    <el-tag size="small" :type="scope.row.priority === 'P0' ? 'danger' : 'info'">{{ scope.row.priority }}</el-tag>
                                </template>
                            </el-table-column>
                            <el-table-column prop="label" label="用例标题" show-overflow-tooltip />
                            <el-table-column label="操作" width="50" align="center">
                                <template #default="scope">
                                    <el-button type="primary" link icon="InfoFilled" @click="showCaseDetailById(scope.row.id)" />
                                </template>
                            </el-table-column>
                        </el-table>
                    </div>
                </div>
            </el-form-item>

            <el-form-item label="计划标题" required>
                <el-input v-model="form.title" placeholder="请输入测试计划名称" clearable />
            </el-form-item>

            <el-form-item label="计划内容" required>
                <div style="width: 100%;">
                    <div style="margin-bottom: 10px;">
                        <el-button type="primary" size="small" @click="generatePlan" :loading="generating" icon="MagicStick">
                            AI 智能生成测试计划
                        </el-button>
                    </div>
                    <el-input 
                        v-model="form.content" 
                        type="textarea" 
                        :rows="12" 
                        placeholder="请输入或点击上方按钮生成计划内容..." 
                    />
                </div>
            </el-form-item>
        </el-form>
        <template #footer>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" @click="savePlan" :loading="saving">保存计划</el-button>
        </template>
    </el-dialog>

    <!-- 查看详情弹窗 -->
    <el-dialog v-model="viewVisible" title="测试计划详情" width="70%">
        <div v-if="currentPlan" class="plan-detail">
            <h3>{{ currentPlan.title }}</h3>
            <div class="meta" style="color: #909399; margin-bottom: 20px;">
                <span>创建时间：{{ $formatDate(currentPlan.created_at) }}</span>
                <span style="margin-left: 20px;">关联用例数：{{ currentPlan.case_ids?.length || 0 }}</span>
            </div>
            <el-divider content-position="left">计划内容</el-divider>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 4px; white-space: pre-wrap; max-height: 400px; overflow-y: auto; margin-bottom: 20px;">
                {{ currentPlan.content }}
            </div>

            <el-divider content-position="left">关联用例 ({{ currentPlan.cases?.length || 0 }})</el-divider>
            <el-table :data="currentPlan.cases" size="small" border stripe max-height="300">
                <el-table-column prop="id" label="ID" width="70" />
                <el-table-column prop="priority" label="优先级" width="80">
                    <template #default="scope">
                        <el-tag :type="scope.row.priority === 'P0' ? 'danger' : scope.row.priority === 'P1' ? 'warning' : 'info'" size="small">
                            {{ scope.row.priority }}
                        </el-tag>
                    </template>
                </el-table-column>
                <el-table-column prop="title" label="用例标题" />
                <el-table-column label="操作" width="80">
                    <template #default="scope">
                        <el-button type="primary" link @click="showCaseDetail(scope.row)">详情</el-button>
                    </template>
                </el-table-column>
            </el-table>
        </div>
    </el-dialog>

    <!-- 用例详情弹窗 -->
    <el-dialog v-model="caseDetailVisible" title="用例详情" width="50%">
        <div v-if="selectedCase" class="case-detail">
            <div style="margin-bottom: 15px; display: flex; justify-content: space-between; align-items: center;">
                <span style="color: #909399; font-size: 13px;">提示：下方区域可直接编辑或全选复制</span>
                <el-button type="primary" size="small" icon="DocumentCopy" @click="copyCaseDetails">复制完整详情</el-button>
            </div>
            
            <div class="case-detail-container">
                <el-input
                    type="textarea"
                    v-model="caseDetailText"
                    :rows="20"
                    readonly
                    class="detail-textarea"
                    placeholder="正在加载详情..."
                />
            </div>
        </div>
    </el-dialog>
  </div>
</template>

<script>
const { ref, reactive, onMounted, watch, computed } = Vue;

export default {
    setup() {
        const plans = ref([]);
        const requirements = ref([]);
        const loadingPlans = ref(false);
        const dialogVisible = ref(false);
        const viewVisible = ref(false);
        const caseDetailVisible = ref(false);
        const isEdit = ref(false);
        const generating = ref(false);
        const saving = ref(false);
        
        const selectedReqIds = ref([]); // 修改为数组
        const transferData = ref([]);
        const currentPlan = ref(null);
        const selectedCase = ref(null);

        const caseDetailText = computed(() => {
            if (!selectedCase.value) return '';
            const c = selectedCase.value;
            // 格式化步骤：识别现有编号并重新统一编号，确保一行一个
            const steps = formatSteps(c.steps).map((s, i) => `${i + 1}. ${s}`).join('\n');
            
            return `【用例标题】\n${c.title}\n\n` +
                   `【优先级】\n${c.priority}\n\n` +
                   `【前置条件】\n${c.precondition || '无'}\n\n` +
                   `【测试步骤】\n${steps || '无'}\n\n` +
                   `【预期结果】\n${c.expected_result || '无'}`;
        });

        // Custom Transfer State
        const availableSearch = ref('');
        const selectedSearch = ref('');
        const availableSelected = ref([]);
        const selectedSelected = ref([]);

        const form = reactive({
            id: null,
            title: '',
            content: '',
            case_ids: []
        });

        // Computed for Custom Transfer
        const availableCases = computed(() => {
            return transferData.value.filter(c => !form.case_ids.includes(c.id));
        });

        const selectedCases = computed(() => {
            return transferData.value.filter(c => form.case_ids.includes(c.id));
        });

        const filteredAvailableCases = computed(() => {
            if (!availableSearch.value) return availableCases.value;
            const kw = availableSearch.value.toLowerCase();
            return availableCases.value.filter(c => 
                c.label.toLowerCase().includes(kw) || 
                (c.point_desc && c.point_desc.toLowerCase().includes(kw))
            );
        });

        const filteredSelectedCases = computed(() => {
            if (!selectedSearch.value) return selectedCases.value;
            const kw = selectedSearch.value.toLowerCase();
            return selectedCases.value.filter(c => 
                c.label.toLowerCase().includes(kw) || 
                (c.point_desc && c.point_desc.toLowerCase().includes(kw))
            );
        });

        const addToSelected = () => {
            const idsToAdd = availableSelected.value.map(c => c.id);
            form.case_ids = [...form.case_ids, ...idsToAdd];
            availableSelected.value = [];
        };

        const removeFromSelected = () => {
            const idsToRemove = selectedSelected.value.map(c => c.id);
            form.case_ids = form.case_ids.filter(id => !idsToRemove.includes(id));
            selectedSelected.value = [];
        };

        // 获取计划列表
        const fetchPlans = async () => {
            loadingPlans.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/test-plans/', { 
                    headers: { Authorization: `Bearer ${token}` } 
                });
                plans.value = res.data;
            } catch(e) {
                console.error('Failed to fetch plans:', e);
            } finally {
                loadingPlans.value = false;
            }
        };

        // 获取需求列表
        const fetchRequirements = async () => {
             const token = localStorage.getItem('token');
             try {
                const res = await axios.get('/api/v1/requirements/', { 
                    params: { limit: 100 },
                    headers: { Authorization: `Bearer ${token}` } 
                });
                requirements.value = res.data.items || res.data || [];
             } catch(e) {
                console.error('Failed to fetch requirements:', e);
             }
        };

        // 加载需求下的所有用例
        const loadCases = async () => {
            if (!selectedReqIds.value || selectedReqIds.value.length === 0) {
                // 如果没有选需求，但已经有选中的用例，保留这些选中的用例在 transferData 中
                // 否则右侧已选列表会变为空（因为 transferData 不包含它们）
                if (form.case_ids.length > 0) {
                    transferData.value = transferData.value.filter(c => form.case_ids.includes(c.id));
                } else {
                    transferData.value = [];
                }
                return;
            }
            const token = localStorage.getItem('token');
            try {
                const reqIdsStr = selectedReqIds.value.join(',');
                const res = await axios.get(`/api/v1/test-design/requirements/${reqIdsStr}/test-tree`, {
                    params: { size: 1000 },
                    headers: { Authorization: `Bearer ${token}` }
                });
                
                const data = res.data.items || res.data;
                const newCases = [];
                if (Array.isArray(data)) {
                    data.forEach(item => {
                        if (item.points) {
                            item.points.forEach(point => {
                                if (point.cases) {
                                    point.cases.forEach(c => {
                                        newCases.push({
                                            id: c.id,
                                            label: c.title,
                                            priority: c.priority,
                                            point_desc: point.description
                                        });
                                    });
                                }
                            });
                        }
                    });
                }
                
                // 重新构建 transferData：
                // 1. 包含新加载的对应需求的用例
                // 2. 包含已经在右侧选中的用例（即使不在新加载的需求里，也要保留以防消失）
                const selectedCasesInTransfer = transferData.value.filter(c => form.case_ids.includes(c.id));
                const newIds = new Set(newCases.map(c => c.id));
                const filteredSelected = selectedCasesInTransfer.filter(c => !newIds.has(c.id));
                
                transferData.value = [...newCases, ...filteredSelected];
            } catch(e) {
                console.error('Failed to load cases:', e);
                ElementPlus.ElMessage.error('加载用例失败');
            }
        };

        const openCreateDialog = () => {
            isEdit.value = false;
            form.id = null;
            form.title = '';
            form.content = '';
            form.case_ids = [];
            selectedReqIds.value = [];
            transferData.value = [];
            dialogVisible.value = true;
            fetchRequirements();
        };

        const viewPlan = async (id) => {
            const token = localStorage.getItem('token');
            try {
                const res = await axios.get(`/api/v1/test-plans/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                currentPlan.value = res.data;
                viewVisible.value = true;
            } catch (e) {
                ElementPlus.ElMessage.error('获取详情失败');
            }
        };

        const editPlan = async (id) => {
            isEdit.value = true;
            const token = localStorage.getItem('token');
            try {
                const res = await axios.get(`/api/v1/test-plans/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                const plan = res.data;
                form.id = plan.id;
                form.title = plan.title;
                form.content = plan.content;
                form.case_ids = plan.case_ids || [];
                
                // 加载已有的用例到穿梭框，这样即使不选择需求，也能看到已选中的用例标题
                if (plan.cases && plan.cases.length > 0) {
                    transferData.value = plan.cases.map(c => ({
                        id: c.id,
                        label: c.title,
                        priority: c.priority
                    }));

                    // 尝试从第一个用例中获取需求 ID 并加载同需求的其它用例
                    try {
                        const caseDetail = await axios.get(`/api/v1/test-design/cases/${plan.cases[0].id}`, {
                            headers: { Authorization: `Bearer ${token}` }
                        });
                        if (caseDetail.data.requirement_id) {
                            selectedReqIds.value = [caseDetail.data.requirement_id];
                            await loadCases();
                        }
                    } catch (e) {
                        console.error('Failed to pre-load requirement cases');
                    }
                }

                await fetchRequirements();
                dialogVisible.value = true;
            } catch (e) {
                ElementPlus.ElMessage.error('获取详情失败');
            }
        };

        /**
         * 调用 AI 生成测试计划建议内容
         * @description 根据选中的用例 ID 列表，请求后端 AI 接口生成计划标题和内容。
         * 重点：为了尊重用户输入，只有在当前标题为空时才会填充 AI 生成的标题。
         */
        const generatePlan = async () => {
            if (form.case_ids.length === 0) {
                ElementPlus.ElMessage.warning('请先勾选用例');
                return;
            }
            generating.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.post('/api/v1/test-plans/generate', {
                    case_ids: form.case_ids
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                
                // 只有当当前标题为空时，才填入 AI 生成的建议标题
                // 这样可以避免覆盖用户已经输入或正在输入的标题
                if (!form.title || form.title.trim() === '') {
                    form.title = res.data.title;
                }
                
                // 填充计划内容
                form.content = res.data.content;
            } catch (e) {
                ElementPlus.ElMessage.error('生成建议失败');
            } finally {
                generating.value = false;
            }
        };

        const savePlan = async () => {
            if (!form.title) {
                ElementPlus.ElMessage.warning('请输入计划标题');
                return;
            }
            if (form.case_ids.length === 0) {
                ElementPlus.ElMessage.warning('请至少选择一个用例');
                return;
            }
            
            saving.value = true;
            const token = localStorage.getItem('token');
            try {
                if (isEdit.value) {
                    await axios.put(`/api/v1/test-plans/${form.id}`, form, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('修改成功');
                } else {
                    await axios.post('/api/v1/test-plans/', form, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    ElementPlus.ElMessage.success('创建成功');
                }
                dialogVisible.value = false;
                fetchPlans();
            } catch (e) {
                ElementPlus.ElMessage.error('保存失败');
            } finally {
                saving.value = false;
            }
        };

        const deletePlan = async (id) => {
            const token = localStorage.getItem('token');
            try {
                // 后端可能还没实现删除，如果没实现则需要补充
                await axios.delete(`/api/v1/test-plans/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                fetchPlans();
            } catch (e) {
                // 如果 404 或 405 说明没接口
                ElementPlus.ElMessage.error('删除失败，请联系管理员');
            }
        };

        const exportPlan = (id) => {
            const token = localStorage.getItem('token');
             axios({
                url: `/api/v1/test-plans/${id}/export`,
                method: 'GET',
                responseType: 'blob',
                headers: { Authorization: `Bearer ${token}` }
            }).then((response) => {
                 const url = window.URL.createObjectURL(new Blob([response.data]));
                 const link = document.createElement('a');
                 link.href = url;
                 link.setAttribute('download', `test_plan_${id}.md`);
                 document.body.appendChild(link);
                 link.click();
            });
        };

        const exportPlanCases = (id) => {
            const token = localStorage.getItem('token');
             axios({
                url: `/api/v1/test-plans/${id}/export-cases`,
                method: 'GET',
                responseType: 'blob',
                headers: { Authorization: `Bearer ${token}` }
            }).then((response) => {
                 const url = window.URL.createObjectURL(new Blob([response.data]));
                 const link = document.createElement('a');
                 link.href = url;
                 link.setAttribute('download', `cases_plan_${id}.md`);
                 document.body.appendChild(link);
                 link.click();
            });
        };

        const exportPlanCasesExcel = (id) => {
            const token = localStorage.getItem('token');
             axios({
                url: `/api/v1/test-plans/${id}/export-excel`,
                method: 'GET',
                responseType: 'blob',
                headers: { Authorization: `Bearer ${token}` }
            }).then((response) => {
                 const url = window.URL.createObjectURL(new Blob([response.data]));
                 const link = document.createElement('a');
                 link.href = url;
                 link.setAttribute('download', `cases_plan_${id}.xlsx`);
                 document.body.appendChild(link);
                 link.click();
            });
        };

        const showCaseDetail = (caseObj) => {
            selectedCase.value = caseObj;
            caseDetailVisible.value = true;
        };

        const showCaseDetailById = async (id) => {
            const token = localStorage.getItem('token');
            try {
                // 我们需要一个通过 ID 获取单个用例详情的接口，或者从 transferData 中寻找
                // 暂时尝试从 transferData 寻找，如果里面没有完整信息，则报错
                // 实际上 transferData 里只有 label, priority
                // 所以我们应该去后端获取详情
                const res = await axios.get(`/api/v1/test-design/cases/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                selectedCase.value = res.data;
                caseDetailVisible.value = true;
            } catch (e) {
                ElementPlus.ElMessage.error('获取用例详情失败');
            }
        };

        onMounted(() => {
            fetchPlans();
        });

        const copyCaseDetails = () => {
            if (!selectedCase.value) return;
            const c = selectedCase.value;
            const steps = formatSteps(c.steps).map((s, i) => `${i + 1}. ${s}`).join('\n');
            const text = `【用例详情】\n标题: ${c.title}\n优先级: ${c.priority}\n\n【前置条件】\n${c.precondition || '无'}\n\n【测试步骤】\n${steps || '无'}\n\n【预期结果】\n${c.expected_result || '无'}`;
            
            navigator.clipboard.writeText(text).then(() => {
                ElementPlus.ElMessage.success('详情已复制到剪贴板');
            }).catch(() => {
                ElementPlus.ElMessage.error('复制失败');
            });
        };

        /**
         * 格式化测试步骤字符串，将其拆分为步骤数组
         * @param {string} steps - 原始测试步骤字符串，可能包含换行符、分号或序号标记
         * @returns {string[]} 格式化后的步骤数组，去除了冗余序号和空白
         * @description 采用多级拆分策略：1.换行符 2.中英文分号 3.数字序号。确保步骤清晰换行。
         */
        const formatSteps = (steps) => {
            if (!steps) return [];
            
            // 1. 基础拆分：首先按换行符拆分并去除空白行
            let lines = steps.split('\n').map(s => s.trim()).filter(s => s !== '');
            
            // 2. 增强拆分：处理中英文分号分隔的情况
            // 使用 flatMap 将每一行再按分号拆分，支持英文分号(;)和中文分号(；)
            lines = lines.flatMap(line => line.split(/\s*[;；]\s*/)).filter(s => s !== '');
            
            // 3. 智能拆分：如果仍然只有一行，尝试按常见的步骤标记拆分（如 "1." "2."）
            if (lines.length === 1) {
                const parts = lines[0].split(/\s*(?=\d+[\.、\)])/).filter(s => s.trim() !== '');
                if (parts.length > 1) {
                    lines = parts;
                }
            }

            // 4. 清理：去除每行行首可能存在的各种序号标记
            return lines.map(line => {
                // 匹配如 "1.", "1、", "(1)", "Step 1:", "步骤1:" 等
                return line.replace(/^(\d+[\.、\)]\s*|Step\s*\d+[:：]\s*|步骤\s*\d+[:：]\s*)/i, '').trim();
            });
        };

        return {
            plans, requirements, loadingPlans, dialogVisible, viewVisible, caseDetailVisible, isEdit, generating, saving,
            selectedReqIds, transferData, currentPlan, selectedCase, caseDetailText, form,
            availableSearch, selectedSearch, availableSelected, selectedSelected,
            availableCases, selectedCases, filteredAvailableCases, filteredSelectedCases,
            addToSelected, removeFromSelected,
            fetchPlans, loadCases, openCreateDialog, viewPlan, editPlan, generatePlan, savePlan, deletePlan, exportPlan, exportPlanCases,
            exportPlanCasesExcel, showCaseDetail, showCaseDetailById, copyCaseDetails, formatSteps
        };
    }
}
</script>

<style scoped>
.custom-transfer-container {
    display: flex;
    flex-direction: row;
    align-items: center;
    width: 100%;
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    padding: 15px;
    background-color: #fcfcfc;
}

.transfer-section {
    flex: 1;
    display: flex;
    flex-direction: column;
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    padding: 0 5px;
    font-weight: bold;
    color: #606266;
    font-size: 14px;
}

.transfer-action-buttons {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 15px;
    padding: 0 15px;
}

.transfer-action-buttons .el-button {
    margin: 0;
}

.detail-textarea :deep(.el-textarea__inner) {
    font-family: "PingFang SC", "Helvetica Neue", Helvetica, "Hiragino Sans GB", "Microsoft YaHei", Arial, sans-serif;
    font-size: 14px;
    line-height: 1.8;
    padding: 15px;
    background-color: #fcfcfc;
    color: #333;
    border: 1px solid #e4e7ed;
    border-radius: 4px;
    resize: none;
}

.case-detail {
    padding: 10px;
}

.plan-detail h3 {
    margin-top: 0;
    color: #303133;
}
.meta span {
    font-size: 14px;
}
.case-detail-container {
    background-color: #f8f9fb;
    padding: 20px;
    border-radius: 8px;
    border: 1px solid #e4e7ed;
    color: #303133;
    line-height: 1.6;
}
.detail-item {
    margin-bottom: 12px;
    display: flex;
    align-items: center;
}
.detail-label {
    font-weight: bold;
    width: 80px;
    color: #606266;
}
.detail-value {
    flex: 1;
}
.section-title {
    font-weight: bold;
    margin-bottom: 8px;
    color: #606266;
    font-size: 14px;
}
.section-content {
    background: #fff;
    padding: 12px;
    border-radius: 4px;
    border: 1px solid #ebeef5;
    white-space: pre-wrap;
    margin-bottom: 15px;
}
.step-row {
    display: flex;
    margin-bottom: 6px;
}
.step-index {
    width: 25px;
    color: #409eff;
    font-weight: bold;
}
.step-text {
    flex: 1;
}
.no-content {
    color: #909399;
    font-style: italic;
}
</style>
