<template>
  <div>
    <el-tabs v-model="activeTab" class="design-tabs">
      <el-tab-pane label="测试设计" name="design">
        <div style="margin-top: 10px;">
          <div style="margin-bottom: 20px; display: flex; align-items: center; justify-content: space-between;">
              <div style="display: flex; gap: 10px; align-items: center;">
                   <el-select 
                       v-model="queryReqIds" 
                       placeholder="请选择需求 (支持多选)" 
                       @change="resetAndLoad" 
                       style="width: 300px;" 
                       filterable 
                       clearable 
                       multiple
                       collapse-tags
                       collapse-tags-indicator
                       v-loading="reqLoading"
                     >
                      <el-option v-for="req in requirements" :key="req.id" :label="req.title" :value="req.id">
                          <span style="float: left">{{ req.title }}</span>
                          <span style="float: right; color: #8492a6; font-size: 13px">ID: {{ req.id }}</span>
                      </el-option>
                  </el-select>
                  <el-input v-model="searchKeyword" placeholder="搜索需求内容..." style="width: 200px;" clearable @keyup.enter="resetAndLoad" @clear="resetAndLoad" />
                  <el-button type="primary" icon="Search" @click="resetAndLoad">查询</el-button>
              </div>
              <div v-if="queryReqIds.length > 0 && treeData.length" style="font-size: 14px; color: #606266;">
                  已加载: <span style="font-weight: bold; color: #409EFF;">{{ designStats.reqCount }}</span> 需求 | 
                  <span style="font-weight: bold; color: #E6A23C;">{{ designStats.pointCount }}</span> 测试点 | 
                  <span style="font-weight: bold; color: #67C23A;">{{ designStats.caseCount }}</span> 测试用例
              </div>
          </div>

          <div style="margin-bottom: 15px; display: flex; gap: 10px; align-items: center;" v-if="queryReqIds.length > 0 && treeData.length">
              <el-popover placement="bottom" :width="300" trigger="click" v-model:visible="batchPointPopVisible">
                  <template #reference>
                      <el-button type="primary" :disabled="!selectedReqIds.length">AI 批量补全测试点</el-button>
                  </template>
                  <div style="display: flex; flex-direction: column; gap: 10px;">
                      <div style="font-weight: bold;">AI 批量补全测试点</div>
                      <div style="font-size: 13px; color: #666;">可以输入全局的要求（如：侧重性能测试）:</div>
                      <el-input v-model="batchGenTypePoints" placeholder="输入生成要求 (可选)..." size="small" clearable />
                      <el-button type="primary" size="small" @click="batchGeneratePoints">开始 AI 补全</el-button>
                  </div>
              </el-popover>

              <el-popover placement="bottom" :width="300" trigger="click" v-model:visible="batchCasePopVisible">
                  <template #reference>
                      <el-button type="success" :disabled="!selectedPointIds.length">AI 批量生成用例</el-button>
                  </template>
                  <div style="display: flex; flex-direction: column; gap: 10px;">
                      <div style="font-weight: bold;">AI 批量生成用例</div>
                      <div style="font-size: 13px; color: #666;">默认涵盖正向、反向、等价类、边界值。也可补充要求:</div>
                      <el-input v-model="batchGenTypeCases" placeholder="如：增加性能测试场景..." size="small" clearable />
                      <el-button type="success" size="small" @click="batchGenerateCases">开始 AI 生成</el-button>
                  </div>
              </el-popover>
          </div>

          <div v-loading="loading">
              <el-scrollbar height="calc(100vh - 280px)" v-if="queryReqIds.length > 0 && treeData.length">
                  <el-table :data="treeData" border stripe ref="reqTable" row-key="id" @selection-change="handleReqSelectionChange">
                      <el-table-column type="selection" width="55" />
                      <!-- 展开列 -->
                      <el-table-column type="expand">
                          <template #default="scope">
                              <div class="points-container" v-if="scope.row.points && scope.row.points.length">
                                  <div v-for="point in scope.row.points" :key="point.id" class="point-block">
                                      <div class="point-header" @click="togglePointExpand(point.id)">
                                          <el-icon :class="['expand-icon', { 'is-expanded': expandedPointIds.includes(point.id) }]">
                                              <ArrowRight />
                                          </el-icon>
                                          <el-checkbox :model-value="selectedPointIds.includes(point.id)" @change="(val) => handlePointSelection(point, val)" @click.stop style="margin-right: 10px;" />
                                          <el-tag type="warning" size="small" effect="plain">{{ point.dimension }}</el-tag>
                                          <span class="point-desc">{{ point.description }}</span>
                                          <el-tag size="small" type="info" style="margin-left: 10px;">{{ point.cases ? point.cases.length : 0 }} 用例</el-tag>
                                          <el-tag :type="point.source === 'AI' ? 'warning' : 'info'" size="small" effect="plain" style="margin-left: 5px;">
                                              {{ point.source === 'AI' ? 'AI' : '人工' }}
                                          </el-tag>
                                          <div class="point-actions" @click.stop>
                                              <el-popover placement="top" :width="250" trigger="click" v-model:visible="point.popVisible">
                                                  <template #reference>
                                                      <el-button type="primary" link size="small" :loading="point.generating">AI 智能生成用例</el-button>
                                                  </template>
                                                  <div style="display: flex; flex-direction: column; gap: 10px;">
                                                      <div style="font-size: 13px; color: #666;">输入重新生成的类型或要求 (可选):</div>
                                                      <el-input v-model="point.genType" placeholder="如: 异常场景、压力测试..." size="small" clearable />
                                                      <el-button type="primary" size="small" @click="generateCases(point)">确定生成</el-button>
                                                  </div>
                                              </el-popover>
                                              <el-button type="primary" link size="small" @click="openAddCase(point)">+ 手动用例</el-button>
                                              <el-button type="danger" link size="small" @click="deletePoint(point, scope.row)">删除</el-button>
                                          </div>
                                      </div>

                                      <!-- Test Cases -->
                                      <div v-show="expandedPointIds.includes(point.id)">
                                          <el-table :data="point.cases" size="small" border v-if="point.cases && point.cases.length" style="margin-top: 5px;">
                                              <el-table-column width="40" align="center">
                                                  <template #default="caseScope">
                                                      <el-checkbox :model-value="selectedCaseIds.includes(caseScope.row.id)" @change="(val) => handleCaseItemSelection(caseScope.row, val)" />
                                                  </template>
                                              </el-table-column>
                                              <el-table-column prop="priority" label="P" width="50" align="center">
                                                  <template #default="caseScope">
                                                      <el-tag size="small" :type="caseScope.row.priority === 'P0' ? 'danger' : 'info'">{{ caseScope.row.priority }}</el-tag>
                                                  </template>
                                              </el-table-column>
                                              <el-table-column label="用例标题" min-width="150">
                                                  <template #default="caseScope">
                                                      <el-popover
                                                          placement="right"
                                                          :width="450"
                                                          trigger="hover"
                                                          popper-class="case-detail-popper"
                                                      >
                                                          <template #reference>
                                                              <span class="case-title-text">{{ caseScope.row.title }}</span>
                                                          </template>
                                                          <div class="case-detail-content">
                                                              <h4 class="detail-title">{{ caseScope.row.title }}</h4>
                                                              <div class="detail-row">
                                                                  <span class="detail-label">优先级:</span>
                                                                  <el-tag size="small" :type="caseScope.row.priority === 'P0' ? 'danger' : 'info'">{{ caseScope.row.priority }}</el-tag>
                                                              </div>
                                                              <div class="detail-row">
                                                                  <span class="detail-label">前置条件:</span>
                                                                  <div class="detail-value">{{ caseScope.row.precondition || '无' }}</div>
                                                              </div>
                                                              <div class="detail-row">
                                                                  <span class="detail-label">测试步骤:</span>
                                                                  <div class="detail-value steps-value">{{ caseScope.row.steps || '无' }}</div>
                                                              </div>
                                                              <div class="detail-row">
                                                                  <span class="detail-label">预期结果:</span>
                                                                  <div class="detail-value">{{ caseScope.row.expected_result || '无' }}</div>
                                                              </div>
                                                          </div>
                                                      </el-popover>
                                                  </template>
                                              </el-table-column>
                                              <el-table-column prop="precondition" label="前置条件" width="150" show-overflow-tooltip />
                                              <el-table-column prop="steps" label="步骤" show-overflow-tooltip />
                                              <el-table-column prop="expected_result" label="预期结果" width="200" show-overflow-tooltip />
                                              <el-table-column prop="source" label="来源" width="80" align="center">
                                                  <template #default="caseScope">
                                                      <el-tag :type="caseScope.row.source === 'AI' ? 'warning' : 'info'" size="small">
                                                          {{ caseScope.row.source === 'AI' ? 'AI' : '人工' }}
                                                      </el-tag>
                                                  </template>
                                              </el-table-column>
                                              <el-table-column label="操作" width="150" fixed="right" align="center">
                                                  <template #default="caseScope">
                                                      <el-button type="primary" link size="small" @click="openEditCase(caseScope.row, point)">编辑</el-button>
                                                      <el-button type="danger" link size="small" @click="deleteCase(caseScope.row, point)">删除</el-button>
                                                  </template>
                                              </el-table-column>
                                          </el-table>
                                          <div v-else class="empty-cases">
                                              暂无用例
                                          </div>
                                      </div>
                                  </div>
                              </div>
                              <div v-else class="empty-points" style="padding: 20px;">
                                  暂无测试点
                              </div>
                          </template>
                      </el-table-column>

      <!-- 常规列 -->
      <el-table-column prop="id" label="需求ID" width="80" />
      <el-table-column prop="content" label="需求内容" min-width="300" />
      <el-table-column label="测试点数量" width="120" align="center">
          <template #default="scope">
              <el-badge :value="scope.row.points_count || 0" :type="(scope.row.points_count > 0) ? 'primary' : 'info'" />
          </template>
      </el-table-column>
      <el-table-column label="用例数量" width="120" align="center">
          <template #default="scope">
              <el-badge :value="scope.row.cases_count || 0" :type="(scope.row.cases_count > 0) ? 'success' : 'info'" />
          </template>
      </el-table-column>
      <el-table-column prop="type" label="类型" width="100" align="center">
          <template #default="scope">
              <el-tag size="small">{{ scope.row.type }}</el-tag>
          </template>
      </el-table-column>
      <el-table-column label="操作" width="300" fixed="right">
          <template #default="scope">
              <el-popover placement="top" :width="250" trigger="click" v-model:visible="scope.row.popVisible">
                                  <template #reference>
                                      <el-button type="primary" link :loading="scope.row.generating">AI 智能补全测试点</el-button>
                                  </template>
                                  <div style="display: flex; flex-direction: column; gap: 10px;">
                                      <div style="font-weight: bold;">补全测试点</div>
                                      <div style="font-size: 13px; color: #666;">输入补充提示或特定维度 (可选):</div>
                                      <el-input v-model="scope.row.genType" placeholder="如: 增加安全性、关注异常流程..." size="small" clearable />
                                      <el-button type="primary" size="small" @click="generatePoints(scope.row)">开始补全</el-button>
                                  </div>
                              </el-popover>
              <el-button type="primary" link @click="openAddPoint(scope.row)">手动测试点</el-button>
              <el-button type="primary" link @click="toggleExpand(scope.row)">详情</el-button>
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
              @size-change="loadTree"
              @current-change="loadTree"
          />
      </div>
      </el-scrollbar>
      <el-empty v-else-if="queryReqIds.length > 0" description="该需求暂无拆解点，请先去需求管理进行分析" />
      <el-empty v-else description="请先选择一个需求" />
      </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="用例库" name="library">
        <div style="margin-top: 10px;">
          <div style="margin-bottom: 20px; display: flex; align-items: center; justify-content: space-between;">
            <div style="display: flex; gap: 10px; align-items: center;">
              <el-input v-model="libSearchKeyword" placeholder="搜索用例标题..." style="width: 250px;" clearable @keyup.enter="loadLibraryCases" @clear="loadLibraryCases" />
              <el-select 
                 v-model="libQueryReqIds" 
                 placeholder="按需求筛选 (多选)" 
                 clearable 
                 multiple
                 collapse-tags
                 @change="loadLibraryCases" 
                 style="width: 250px;"
               >
                <el-option v-for="req in requirements" :key="req.id" :label="req.title" :value="req.id" />
              </el-select>
              <el-select 
                v-model="libPriority" 
                placeholder="优先级 (多选)" 
                clearable 
                multiple
                collapse-tags
                @change="loadLibraryCases" 
                style="width: 150px;"
              >
                <el-option label="P0" value="P0" />
                <el-option label="P1" value="P1" />
                <el-option label="P2" value="P2" />
                <el-option label="P3" value="P3" />
              </el-select>
              <el-button type="primary" icon="Search" @click="loadLibraryCases">查询</el-button>
              <el-button type="danger" plain icon="Delete" :disabled="libSelectedCaseIds.length === 0" @click="batchDeleteCases">批量删除</el-button>
              <el-button @click="exportAll" :disabled="queryReqIds.length === 0 && (!libSelectedCaseIds || libSelectedCaseIds.length === 0)">导出用例</el-button>
            </div>
            <div style="font-size: 14px; color: #606266;">
                共找到 <span style="font-weight: bold; color: #409EFF;">{{ libTotal }}</span> 条测试用例
            </div>
          </div>

          <el-table :data="libraryCases" border stripe v-loading="libLoading" @selection-change="handleLibSelectionChange">
            <el-table-column type="selection" width="55" />
            <el-table-column prop="id" label="ID" width="70" align="center" />
            <el-table-column prop="priority" label="P" width="60" align="center">
              <template #default="scope">
                <el-tag size="small" :type="scope.row.priority === 'P0' ? 'danger' : 'info'">{{ scope.row.priority }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="title" label="用例标题" min-width="200" show-overflow-tooltip />
            <el-table-column prop="point_description" label="测试点" min-width="200" show-overflow-tooltip />
            <el-table-column prop="requirement_title" label="所属需求" min-width="150" show-overflow-tooltip />
            <el-table-column prop="source" label="来源" width="80" align="center">
              <template #default="scope">
                <el-tag :type="scope.row.source === 'AI' ? 'warning' : 'info'" size="small">
                  {{ scope.row.source === 'AI' ? 'AI' : '人工' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180" align="center">
              <template #default="scope">
                <el-button type="primary" link size="small" @click="viewCaseDetail(scope.row)">详情</el-button>
                <el-button type="primary" link size="small" @click="editCaseFromLib(scope.row)">编辑</el-button>
                <el-button type="danger" link size="small" @click="deleteCaseFromLib(scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>

          <div style="margin-top: 20px; display: flex; justify-content: center;">
            <el-pagination
              v-model:current-page="libCurrentPage"
              v-model:page-size="libPageSize"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              :total="libTotal"
              @size-change="loadLibraryCases"
              @current-change="loadLibraryCases"
            />
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- Add Point Dialog -->
    <el-dialog v-model="pointDialogVisible" title="新增测试点" width="500px">
        <el-form :model="pointForm" label-position="top">
            <el-form-item label="测试点描述" required>
                <el-input v-model="pointForm.description" type="textarea" placeholder="例如：验证登录成功跳转" />
            </el-form-item>
            <el-form-item label="维度" required>
                <el-select v-model="pointForm.dimension" style="width: 100%;">
                    <el-option label="功能测试" value="功能测试" />
                    <el-option label="安全性测试" value="安全性测试" />
                    <el-option label="性能测试" value="性能测试" />
                    <el-option label="兼容性测试" value="兼容性测试" />
                    <el-option label="易用性测试" value="易用性测试" />
                </el-select>
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="pointDialogVisible = false">取消</el-button>
                <el-button type="primary" @click="createPoint">确定</el-button>
            </span>
        </template>
    </el-dialog>

    <!-- Add/Edit Case Dialog -->
    <el-dialog v-model="caseDialogVisible" :title="isEditCase ? '编辑测试用例' : '新增测试用例'" width="600px">
        <el-form :model="caseForm" label-position="top">
            <el-form-item label="用例标题" required>
                <el-input v-model="caseForm.title" placeholder="请输入用例标题" clearable />
            </el-form-item>
            <el-form-item label="优先级" required>
                <el-radio-group v-model="caseForm.priority">
                    <el-radio label="P0">P0</el-radio>
                    <el-radio label="P1">P1</el-radio>
                    <el-radio label="P2">P2</el-radio>
                </el-radio-group>
            </el-form-item>
            <el-form-item label="前置条件">
                <el-input v-model="caseForm.precondition" placeholder="例如：用户已登录" clearable />
            </el-form-item>
            <el-form-item label="步骤" required>
                <el-input v-model="caseForm.steps" type="textarea" :rows="5" placeholder="1. 输入账号...&#10;2. 输入密码...&#10;3. 点击登录" />
            </el-form-item>
            <el-form-item label="预期结果" required>
                <el-input v-model="caseForm.expected_result" type="textarea" :rows="3" placeholder="登录成功并跳转到首页" />
            </el-form-item>
        </el-form>
        <template #footer>
            <span class="dialog-footer">
                <el-button @click="caseDialogVisible = false">取消</el-button>
                <el-button type="primary" @click="submitCase">确定</el-button>
            </span>
        </template>
    </el-dialog>

    <!-- Case Detail Dialog -->
    <el-dialog v-model="caseDetailVisible" title="用例详情" width="650px" destroy-on-close>
        <div v-if="selectedCase" class="case-detail-modal">
            <div class="case-detail-actions" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <span style="color: #909399; font-size: 13px;">提示：下方区域可直接全选复制</span>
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
const { ref, reactive, onMounted, computed } = Vue;
const { useRoute } = VueRouter;

export default {
    setup() {
        const route = useRoute();
        const reqTable = ref(null);
        const requirements = ref([]);
        const reqLoading = ref(false);
        const queryReqIds = ref([]); // 修改为多选数组
        const treeData = ref([]);
        const loading = ref(false);
        const total = ref(0);
        const currentPage = ref(1);
        const pageSize = ref(10);
        const searchKeyword = ref('');
        const batchGenTypePoints = ref('');
        const batchGenTypeCases = ref('');
        const batchPointPopVisible = ref(false);
        const batchCasePopVisible = ref(false);
        const activeTab = ref('design');

        // Computed stats for Design Tab
        const designStats = computed(() => {
            let totalPoints = 0;
            let totalCases = 0;
            treeData.value.forEach(req => {
                if (req.points) {
                    totalPoints += req.points.length;
                    req.points.forEach(point => {
                        if (point.cases) {
                            totalCases += point.cases.length;
                        }
                    });
                }
            });
            return {
                reqCount: treeData.value.length,
                pointCount: totalPoints,
                caseCount: totalCases
            };
        });

        // Library State
        const libraryCases = ref([]);
        const libLoading = ref(false);
        const libTotal = ref(0);
        const libCurrentPage = ref(1);
        const libPageSize = ref(10);
        const libSearchKeyword = ref('');
        const libQueryReqIds = ref([]); // 修改为多选数组
        const libPriority = ref([]); // 修改为多选数组
        const libSelectedCaseIds = ref([]);
        const caseDetailVisible = ref(false);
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

        // Selection state
        const selectedReqIds = ref([]);
        const selectedPointIds = ref([]);
        const selectedCaseIds = ref([]);
        const expandedPointIds = ref([]);

        // Dialogs
        const pointDialogVisible = ref(false);
        const pointForm = reactive({ description: '', dimension: '功能测试', itemId: null });
        
        const caseDialogVisible = ref(false);
        const isEditCase = ref(false);
        const caseForm = reactive({ id: null, title: '', priority: 'P1', precondition: '', steps: '', expected_result: '', pointId: null });

        const toggleExpand = (row) => {
            reqTable.value.toggleRowExpansion(row);
        };

        const togglePointExpand = (pointId) => {
            const index = expandedPointIds.value.indexOf(pointId);
            if (index > -1) {
                expandedPointIds.value.splice(index, 1);
            } else {
                expandedPointIds.value.push(pointId);
            }
        };

        const resetAndLoad = () => {
            currentPage.value = 1;
            loadTree();
        };

        const loadTree = async () => {
            if (!queryReqIds.value || queryReqIds.value.length === 0) {
                treeData.value = [];
                total.value = 0;
                return;
            }
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const reqIdsStr = queryReqIds.value.join(',');
                const res = await axios.get(`/api/v1/test-design/requirements/${reqIdsStr}/test-tree`, {
                    params: {
                        keyword: searchKeyword.value,
                        page: currentPage.value,
                        size: pageSize.value
                    },
                    headers: { Authorization: `Bearer ${token}` }
                });
                
                // 兼容处理：支持分页格式 items 或直接数组格式
                const rawItems = res.data.items || res.data;
                const totalCount = res.data.total !== undefined ? res.data.total : (Array.isArray(rawItems) ? rawItems.length : 0);

                if (!Array.isArray(rawItems)) {
                    treeData.value = [];
                    total.value = 0;
                    return;
                }

                // Initialize genType and other UI states
                const items = rawItems.map(item => ({
                    ...item,
                    genType: '',
                    popVisible: false,
                    points: (item.points || []).map(p => ({
                        ...p,
                        genType: '',
                        popVisible: false,
                        cases: (p.cases || []).map(c => ({
                            ...c
                        }))
                    }))
                }));
                treeData.value = items;
                total.value = totalCount;
            } catch (e) {
                if (e.response && e.response.status === 404) {
                    treeData.value = [];
                    total.value = 0;
                } else {
                    console.error('Failed to load test tree:', e);
                    if (e.response && e.response.status !== 404) {
                        ElementPlus.ElMessage.error('加载失败: ' + (e.response.data?.detail || '服务器错误'));
                    }
                }
            } finally {
                loading.value = false;
            }
        };

        // Selection Handlers
        const handleReqSelectionChange = (selection) => {
            const currentSelectedReqIds = new Set(selection.map(item => item.id));
            const pointIdsSet = new Set(selectedPointIds.value);
            const caseIdsSet = new Set(selectedCaseIds.value);
            
            // 处理勾选：将新勾选的需求下属所有点和用例加入集合
            selection.forEach(item => {
                if (item.points) {
                    item.points.forEach(point => {
                        pointIdsSet.add(point.id);
                        if (point.cases) {
                            point.cases.forEach(c => caseIdsSet.add(c.id));
                        }
                    });
                }
            });
            
            // 处理取消勾选：找出当前页中被取消勾选的需求，移除其下属所有点和用例
            const currentVisibleIds = treeData.value.map(i => i.id);
            const unselectedVisibleIds = currentVisibleIds.filter(id => !currentSelectedReqIds.has(id));
            
            unselectedVisibleIds.forEach(id => {
                const item = treeData.value.find(i => i.id === id);
                if (item && item.points) {
                    item.points.forEach(point => {
                        pointIdsSet.delete(point.id);
                        if (point.cases) {
                            point.cases.forEach(c => caseIdsSet.delete(c.id));
                        }
                    });
                }
            });

            // 更新状态
            selectedReqIds.value = Array.from(currentSelectedReqIds);
            selectedPointIds.value = Array.from(pointIdsSet);
            selectedCaseIds.value = Array.from(caseIdsSet);
        };

        const handlePointSelection = (point, checked) => {
            const pointIdsSet = new Set(selectedPointIds.value);
            const caseIdsSet = new Set(selectedCaseIds.value);

            if (checked) {
                pointIdsSet.add(point.id);
                if (point.cases) {
                    point.cases.forEach(c => caseIdsSet.add(c.id));
                }
            } else {
                pointIdsSet.delete(point.id);
                if (point.cases) {
                    point.cases.forEach(c => caseIdsSet.delete(c.id));
                }
            }

            selectedPointIds.value = Array.from(pointIdsSet);
            selectedCaseIds.value = Array.from(caseIdsSet);
        };

        const handleCaseItemSelection = (caseItem, checked) => {
            const caseIdsSet = new Set(selectedCaseIds.value);
            if (checked) {
                caseIdsSet.add(caseItem.id);
            } else {
                caseIdsSet.delete(caseItem.id);
            }
            selectedCaseIds.value = Array.from(caseIdsSet);
        };

        const deletePoint = async (point, item) => {
            try {
                await ElementPlus.ElMessageBox.confirm('确定要删除该测试点吗？关联的用例也将被删除。', '警告', {
                    type: 'warning'
                });
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/test-design/test-points/${point.id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                const deletedCasesCount = point.cases ? point.cases.length : 0;
                item.points = item.points.filter(p => p.id !== point.id);
                item.points_count = Math.max(0, (item.points_count || 1) - 1);
                item.cases_count = Math.max(0, (item.cases_count || deletedCasesCount) - deletedCasesCount);
                
                selectedPointIds.value = selectedPointIds.value.filter(id => id !== point.id);
                ElementPlus.ElMessage.success('删除成功');
            } catch (e) {
                if (e !== 'cancel') {
                    ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

        const batchGeneratePoints = async () => {
            batchPointPopVisible.value = false;
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/test-design/batch-generate-points', selectedReqIds.value, {
                    params: { gen_type: batchGenTypePoints.value },
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('批量生成测试点任务已提交');
                batchGenTypePoints.value = '';
                loadTree();
            } catch (e) {
                ElementPlus.ElMessage.error('批量生成失败');
            } finally {
                loading.value = false;
            }
        };

        const batchGenerateCases = async () => {
            batchCasePopVisible.value = false;
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/test-design/batch-generate-cases', selectedPointIds.value, {
                    params: { gen_type: batchGenTypeCases.value },
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('批量生成用例任务已提交');
                batchGenTypeCases.value = '';
                loadTree();
                loadLibraryCases();
            } catch (e) {
                ElementPlus.ElMessage.error('批量生成失败');
            } finally {
                loading.value = false;
            }
        };

        // Points
        const generatePoints = async (item) => {
            item.popVisible = false;
            item.generating = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.post(`/api/v1/test-design/requirement-items/${item.id}/generate-points`, {}, {
                    params: { gen_type: item.genType },
                    headers: { Authorization: `Bearer ${token}` }
                });
                if (!item.points) item.points = [];
                const newPoints = res.data.map(p => ({ ...p, cases: [] }));
                item.points.push(...newPoints);
                item.points_count = (item.points_count || 0) + newPoints.length;
                ElementPlus.ElMessage.success('生成成功');
            } catch (e) {
                ElementPlus.ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message));
            } finally {
                item.generating = false;
            }
        };

        const openAddPoint = (item) => {
            pointForm.itemId = item.id;
            pointForm.description = '';
            pointForm.dimension = '功能测试';
            pointDialogVisible.value = true;
        };

        const createPoint = async () => {
            try {
                const token = localStorage.getItem('token');
                const res = await axios.post(`/api/v1/test-design/requirement-items/${pointForm.itemId}/points`, {
                    description: pointForm.description,
                    dimension: pointForm.dimension
                }, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                const item = treeData.value.find(i => i.id === pointForm.itemId);
                if (item) {
                    if (!item.points) item.points = [];
                    item.points.push({ ...res.data, cases: [] });
                    item.points_count = (item.points_count || 0) + 1;
                }
                pointDialogVisible.value = false;
                ElementPlus.ElMessage.success('添加成功');
            } catch (e) {
                ElementPlus.ElMessage.error('添加失败');
            }
        };

        // Cases
        const generateCases = async (point) => {
            point.popVisible = false;
            point.generating = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.post(`/api/v1/test-design/test-points/${point.id}/generate-cases`, {}, {
                    params: { gen_type: point.genType },
                    headers: { Authorization: `Bearer ${token}` }
                });
                if (!point.cases) point.cases = [];
                const newCases = res.data.map(c => ({ ...c }));
                point.cases.push(...newCases);
                ElementPlus.ElMessage.success('生成成功');
                loadLibraryCases();
            } catch (e) {
                ElementPlus.ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message));
            } finally {
                point.generating = false;
            }
        };

        const openAddCase = (point) => {
            caseForm.pointId = point.id;
            caseForm.id = null;
            caseForm.title = '';
            caseForm.priority = 'P1';
            caseForm.precondition = '';
            caseForm.steps = '';
            caseForm.expected_result = '';
            isEditCase.value = false;
            caseDialogVisible.value = true;
        };

        const openEditCase = (caseItem, point) => {
            caseForm.pointId = point.id;
            caseForm.id = caseItem.id;
            caseForm.title = caseItem.title;
            caseForm.priority = caseItem.priority;
            caseForm.precondition = caseItem.precondition;
            caseForm.steps = caseItem.steps;
            caseForm.expected_result = caseItem.expected_result;
            isEditCase.value = true;
            caseDialogVisible.value = true;
        };

        const submitCase = async () => {
            try {
                if (isEditCase.value) {
                    // 编辑模式：直接同步到服务器
                    const token = localStorage.getItem('token');
                    await axios.put(`/api/v1/test-design/test-cases/${caseForm.id}`, {
                        title: caseForm.title,
                        priority: caseForm.priority,
                        precondition: caseForm.precondition,
                        steps: caseForm.steps,
                        expected_result: caseForm.expected_result
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                    
                    // 更新设计页面的本地状态
                    treeData.value.forEach(item => {
                        if (item.points) {
                            item.points.forEach(p => {
                                if (p.cases) {
                                    const index = p.cases.findIndex(c => c.id === caseForm.id);
                                    if (index > -1) {
                                        p.cases[index] = {
                                            ...p.cases[index],
                                            title: caseForm.title,
                                            priority: caseForm.priority,
                                            precondition: caseForm.precondition,
                                            steps: caseForm.steps,
                                            expected_result: caseForm.expected_result,
                                            isDirty: false
                                        };
                                    }
                                }
                            });
                        }
                    });

                    // 更新用例库
                    loadLibraryCases();
                    
                    caseDialogVisible.value = false;
                    ElementPlus.ElMessage.success('更新成功');
                } else {
                    // 新增模式：保持原有逻辑（先本地后保存）或直接同步
                    // 为了统一，这里也改为直接同步
                    const token = localStorage.getItem('token');
                    const res = await axios.post(`/api/v1/test-design/test-points/${caseForm.pointId}/cases`, {
                        title: caseForm.title,
                        priority: caseForm.priority,
                        precondition: caseForm.precondition,
                        steps: caseForm.steps,
                        expected_result: caseForm.expected_result
                    }, {
                        headers: { Authorization: `Bearer ${token}` }
                    });

                    // 更新设计页面的本地状态
                    treeData.value.forEach(item => {
                        if (item.points) {
                            const point = item.points.find(p => p.id === caseForm.pointId);
                            if (point) {
                                if (!point.cases) point.cases = [];
                                point.cases.push({ ...res.data, isDirty: false });
                                item.cases_count = (item.cases_count || 0) + 1;
                            }
                        }
                    });

                    // 更新用例库
                    loadLibraryCases();
                    
                    caseDialogVisible.value = false;
                    ElementPlus.ElMessage.success('新增成功');
                }
            } catch (e) {
                console.error(e);
                ElementPlus.ElMessage.error('操作失败: ' + (e.response?.data?.detail || e.message));
            }
        };

        const deleteCase = async (caseItem, point) => {
            try {
                await ElementPlus.ElMessageBox.confirm('确定要删除该测试用例吗？', '警告', {
                    type: 'warning'
                });

                const isNew = String(caseItem.id).startsWith('temp_');
                if (!isNew) {
                    const token = localStorage.getItem('token');
                    await axios.delete(`/api/v1/test-design/test-cases/${caseItem.id}`, {
                        headers: { Authorization: `Bearer ${token}` }
                    });
                }

                point.cases = point.cases.filter(c => c.id !== caseItem.id);
                // 更新父节点的用例总数
                const parentItem = treeData.value.find(item => item.points && item.points.some(p => p.id === point.id));
                if (parentItem) {
                    parentItem.cases_count = Math.max(0, (parentItem.cases_count || 1) - 1);
                }
                selectedCaseIds.value = selectedCaseIds.value.filter(id => id !== caseItem.id);
                ElementPlus.ElMessage.success('删除成功');
                loadLibraryCases();
            } catch (e) {
                if (e !== 'cancel') {
                    ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

        const exportAll = () => {
             const token = localStorage.getItem('token');
             const data = {
                case_ids: libSelectedCaseIds.value.length > 0 ? libSelectedCaseIds.value : null,
                keyword: libSearchKeyword.value || null,
                priority: libPriority.value.length > 0 ? libPriority.value.join(',') : null,
                requirement_id: libQueryReqIds.value.length > 0 ? libQueryReqIds.value.join(',') : (queryReqIds.value.length > 0 ? queryReqIds.value.join(',') : null)
             };
             
             axios({
                url: `/api/v1/test-design/test-cases/export`,
                method: 'POST',
                data: data,
                responseType: 'blob',
                headers: { Authorization: `Bearer ${token}` }
            }).then((response) => {
                 const url = window.URL.createObjectURL(new Blob([response.data]));
                 const link = document.createElement('a');
                 link.href = url;
                 link.setAttribute('download', `测试用例导出_${new Date().getTime()}.xlsx`);
                 document.body.appendChild(link);
                 link.click();
                 document.body.removeChild(link);
            }).catch(e => {
                ElementPlus.ElMessage.error('导出失败');
            });
        };

        const handleCurrentChange = (val) => {
            currentPage.value = val;
            loadTree();
        };

        const handleLibSelectionChange = (selection) => {
            libSelectedCaseIds.value = selection.map(item => item.id);
        };

        const batchDeleteCases = async () => {
            if (libSelectedCaseIds.value.length === 0) return;
            
            try {
                await ElementPlus.ElMessageBox.confirm(
                    `确定要删除选中的 ${libSelectedCaseIds.value.length} 个测试用例吗？`,
                    '批量删除',
                    {
                        confirmButtonText: '确定',
                        cancelButtonText: '取消',
                        type: 'warning'
                    }
                );
                
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/test-design/test-cases/batch-delete', libSelectedCaseIds.value, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                
                ElementPlus.ElMessage.success('删除成功');
                libSelectedCaseIds.value = [];
                loadLibraryCases();
            } catch (e) {
                if (e !== 'cancel') {
                    ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

        const loadLibraryCases = async () => {
            libLoading.value = true;
            try {
                const token = localStorage.getItem('token');
                const reqIdsStr = libQueryReqIds.value.length > 0 ? libQueryReqIds.value.join(',') : '';
                const priorityStr = libPriority.value.length > 0 ? libPriority.value.join(',') : '';
                const res = await axios.get('/api/v1/test-design/test-cases', {
                    params: {
                        keyword: libSearchKeyword.value,
                        priority: priorityStr,
                        requirement_id: reqIdsStr,
                        page: libCurrentPage.value,
                        size: libPageSize.value
                    },
                    headers: { Authorization: `Bearer ${token}` }
                });
                libraryCases.value = res.data.items;
                libTotal.value = res.data.total;
            } catch (e) {
                ElementPlus.ElMessage.error('加载用例库失败');
            } finally {
                libLoading.value = false;
            }
        };

        const handleLibSizeChange = (val) => {
            libPageSize.value = val;
            loadLibraryCases();
        };

        const handleLibCurrentChange = (val) => {
            libCurrentPage.value = val;
            loadLibraryCases();
        };

        const viewCaseDetail = (row) => {
            selectedCase.value = row;
            caseDetailVisible.value = true;
        };

        const editCaseFromLib = (row) => {
            isEditCase.value = true;
            caseForm.id = row.id;
            caseForm.title = row.title;
            caseForm.priority = row.priority;
            caseForm.precondition = row.precondition;
            caseForm.steps = row.steps;
            caseForm.expected_result = row.expected_result;
            caseForm.pointId = row.test_point_id;
            caseDialogVisible.value = true;
        };

        const deleteCaseFromLib = async (row) => {
            try {
                await ElementPlus.ElMessageBox.confirm('确定要删除该测试用例吗？', '警告', {
                    type: 'warning'
                });
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/test-design/test-cases/${row.id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('删除成功');
                loadLibraryCases();
                // If the deleted case is in the current tree view, reload it too
                if (queryReqIds.value.length > 0) loadTree();
            } catch (e) {
                if (e !== 'cancel') {
                    ElementPlus.ElMessage.error('删除失败');
                }
            }
        };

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

        const fetchRequirements = async () => {
            reqLoading.value = true;
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/requirements/', {
                    params: { limit: 100 }, // 获取更多需求供下拉选择
                    headers: { Authorization: `Bearer ${token}` }
                });
                
                if (res.data && res.data.items) {
                    requirements.value = res.data.items;
                } else if (Array.isArray(res.data)) {
                    requirements.value = res.data;
                } else {
                    requirements.value = [];
                }
                
                if (route.query.reqId) {
                    queryReqIds.value = [parseInt(route.query.reqId)];
                    loadTree();
                }
            } catch (e) {
                console.error('Failed to fetch requirements:', e);
                ElementPlus.ElMessage.error('加载需求列表失败');
            } finally {
                reqLoading.value = false;
            }
        };

        onMounted(() => {
            fetchRequirements();
            loadLibraryCases();
        });

        return {
            requirements, reqLoading, queryReqIds, treeData, loading, loadTree, designStats,
            pointDialogVisible, pointForm, generatePoints, openAddPoint, createPoint,
            caseDialogVisible, caseForm, generateCases, openAddCase, openEditCase, submitCase, deleteCase, isEditCase,
            exportAll, reqTable, toggleExpand, togglePointExpand, expandedPointIds,
            total, currentPage, pageSize, searchKeyword, resetAndLoad,
            batchGenTypePoints, batchGenTypeCases,
            batchPointPopVisible, batchCasePopVisible,
            selectedReqIds, selectedPointIds, selectedCaseIds,
            handleReqSelectionChange, handlePointSelection, handleCaseItemSelection,
            deletePoint, batchGeneratePoints, batchGenerateCases,
            activeTab,
            libraryCases, libLoading, libTotal, libCurrentPage, libPageSize,
            libSearchKeyword, libQueryReqIds, libPriority, libSelectedCaseIds,
            handleLibSelectionChange, loadLibraryCases, handleLibSizeChange, handleLibCurrentChange,
            viewCaseDetail, editCaseFromLib, deleteCaseFromLib, batchDeleteCases,
            caseDetailVisible, selectedCase, caseDetailText, copyCaseDetails, formatSteps
        };
    }
}
</script>

<style scoped>
.design-tabs {
    background: #fff;
    padding: 20px;
    border-radius: 8px;
    min-height: calc(100vh - 120px);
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

.case-detail-modal {
    padding: 10px;
}

.points-container {
    padding: 10px 20px;
    border-left: 2px solid #e4e7ed;
    background-color: #fcfcfc;
}

.point-block {
    margin-bottom: 15px;
    border: 1px solid #f0f2f5;
    border-radius: 4px;
    background: #fff;
    overflow: hidden;
}

.point-header {
    display: flex;
    align-items: center;
    padding: 8px 12px;
    cursor: pointer;
    background-color: #fdf6ec;
    transition: background-color 0.3s;
}

.point-header:hover {
    background-color: #faecd8;
}

.expand-icon {
    margin-right: 8px;
    transition: transform 0.3s;
    color: #e6a23c;
}

.expand-icon.is-expanded {
    transform: rotate(90deg);
}

.point-desc {
    flex: 1;
    font-size: 14px;
    font-weight: 500;
    color: #303133;
    margin-left: 10px;
}

.point-actions {
    margin-left: 20px;
    display: flex;
    gap: 10px;
}

.case-title-text {
    color: #409eff;
    cursor: pointer;
    text-decoration: underline;
    text-underline-offset: 4px;
}

.case-detail-content {
    padding: 20px;
    background-color: #f8f9fb;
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

.detail-section {
    margin-bottom: 15px;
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
    word-break: break-all;
}

.steps-value {
    font-family: inherit;
}

.empty-cases {
    padding: 15px;
    text-align: center;
    color: #909399;
    font-size: 13px;
    background: #fafafa;
    border: 1px dashed #ebeef5;
    margin: 5px;
}

.empty-points {
    color: #999;
    text-align: center;
    font-size: 14px;
    font-style: italic;
    padding: 20px;
}

:deep(.case-detail-popper) {
    padding: 15px !important;
}

.lib-toolbar {
    margin-bottom: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
</style>