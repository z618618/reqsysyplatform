<template>
  <div v-loading="loading">
    <el-row :gutter="20">
      <el-col :span="4">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Files /></el-icon>
              <span style="margin-left: 8px">需求文档</span>
            </div>
          </template>
          <div style="font-size: 28px; font-weight: bold; color: #409EFF;">{{ stats.requirements.total_docs }}</div>
          <div style="margin-top: 10px; font-size: 13px; color: #909399;">需求文档总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Document /></el-icon>
              <span style="margin-left: 8px">需求点统计</span>
            </div>
          </template>
          <div style="font-size: 28px; font-weight: bold; color: #409EFF;">{{ stats.requirements.total }}</div>
          <div style="margin-top: 10px; font-size: 13px; color: #909399;">
            <span style="color: #67C23A;">已采纳: {{ stats.requirements.accepted }}</span>
            <span style="margin-left: 10px; color: #F56C6C;">未采纳: {{ stats.requirements.rejected }}</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="5">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Tickets /></el-icon>
              <span style="margin-left: 8px">测试用例</span>
            </div>
          </template>
          <div style="font-size: 28px; font-weight: bold; color: #67C23A;">{{ stats.test_cases.total }}</div>
          <div style="margin-top: 10px; font-size: 13px; color: #909399;">全库累计生成</div>
        </el-card>
      </el-col>
      <el-col :span="5">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Calendar /></el-icon>
              <span style="margin-left: 8px">测试计划</span>
            </div>
          </template>
          <div style="font-size: 28px; font-weight: bold; color: #E6A23C;">{{ stats.test_plans.total }}</div>
          <div style="margin-top: 10px; font-size: 13px; color: #909399;">已发布计划</div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><FolderOpened /></el-icon>
              <span style="margin-left: 8px">活跃项目</span>
            </div>
          </template>
          <div style="font-size: 28px; font-weight: bold; color: #909399;">{{ stats.projects.total }}</div>
          <div style="margin-top: 10px; font-size: 13px; color: #909399;">项目管理总数</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px;">
        <h3>快速开始</h3>
        <el-steps :active="0" finish-status="success" simple>
            <el-step title="创建需求" icon="Document" />
            <el-step title="AI 智能分析" icon="Cpu" />
            <el-step title="生成用例" icon="Edit" />
            <el-step title="导出计划" icon="Download" />
        </el-steps>
        <div style="margin-top: 20px; text-align: center;">
            <el-button type="primary" size="large" @click="$router.push('/requirements')">开始创建需求</el-button>
        </div>
    </el-card>
  </div>
</template>
<script>
const { ref, onMounted } = Vue;

export default {
    setup() {
        const loading = ref(false);
        const stats = ref({
            requirements: { total: 0, accepted: 0, rejected: 0, total_docs: 0 },
            test_cases: { total: 0 },
            test_plans: { total: 0 },
            projects: { total: 0 }
        });

        const fetchStats = async () => {
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const response = await axios.get('/api/v1/system/stats', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                stats.value = response.data;
            } catch (e) {
                console.error('Failed to fetch stats:', e);
            } finally {
                loading.value = false;
            }
        };

        onMounted(fetchStats);

        return {
            loading,
            stats
        }
    }
}
</script>
