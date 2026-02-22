<template>
  <el-container style="height: 100vh;" v-if="!isLoginPage">
    <el-aside width="200px" style="background-color: #fff; border-right: 1px solid #dcdfe6;">
      <div style="height: 60px; line-height: 60px; text-align: center; font-weight: bold; font-size: 16px; color: #409EFF; border-bottom: 1px solid #dcdfe6;">
        AI 智能研发管理平台
      </div>
      <el-menu :router="true" :default-active="$route.path" style="border-right: none;">
        <el-menu-item index="/">
          <el-icon><HomeFilled /></el-icon>
          <span>系统首页</span>
        </el-menu-item>
        
        <el-sub-menu index="project">
          <template #title>
            <el-icon><Folder /></el-icon>
            <span>项目管理</span>
          </template>
          <el-menu-item index="/projects">
            <el-icon><Menu /></el-icon>
            <span>项目列表</span>
          </el-menu-item>
          <el-menu-item index="/files">
            <el-icon><Files /></el-icon>
            <span>文件管理</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="requirement">
          <template #title>
            <el-icon><Document /></el-icon>
            <span>需求分析</span>
          </template>
          <el-menu-item index="/requirements">
            <el-icon><List /></el-icon>
            <span>需求列表</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="test">
          <template #title>
            <el-icon><Edit /></el-icon>
            <span>测试设计</span>
          </template>
          <el-menu-item index="/test-design">
            <el-icon><Checked /></el-icon>
            <span>测试用例库</span>
          </el-menu-item>
          <el-menu-item index="/test-plans">
            <el-icon><Tickets /></el-icon>
            <span>测试计划</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </template>
          <el-menu-item index="/llm-config">
            <el-icon><Cpu /></el-icon>
            <span>大模型配置</span>
          </el-menu-item>
          <el-menu-item index="/users">
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header style="background-color: #fff; border-bottom: 1px solid #dcdfe6; display: flex; align-items: center; justify-content: space-between;">
        <div style="font-size: 18px; font-weight: bold; color: #303133;">
          {{ currentPageName }}
        </div>
        <el-dropdown>
          <span class="el-dropdown-link" style="cursor: pointer; display: flex; align-items: center;">
            <el-avatar :size="32" style="margin-right: 8px;">A</el-avatar>
            管理员
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item>个人中心</el-dropdown-item>
              <el-dropdown-item divided @click="handleLogout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>
      <el-main style="background-color: #f0f2f5;">
        <router-view></router-view>
      </el-main>
    </el-container>
  </el-container>
  <router-view v-else></router-view>
</template>

<script>
const { computed } = Vue;
const { useRoute, useRouter } = VueRouter;

export default {
  setup() {
    const route = useRoute();
    const router = useRouter();
    
    const isLoginPage = computed(() => {
        return route.path === '/login';
    });

    const currentPageName = computed(() => {
        const map = {
            '/': '系统首页',
            '/projects': '项目管理 / 项目列表',
            '/files': '项目管理 / 文件管理',
            '/requirements': '需求分析 / 需求列表',
            '/test-design': '测试设计 / 测试用例库',
            '/test-plans': '测试设计 / 测试计划',
            '/llm-config': '系统设置 / 大模型配置',
            '/users': '系统设置 / 用户管理'
        };
        if (route.path.startsWith('/requirements/')) return '需求分析 / 需求详情';
        return map[route.path] || '';
    });

    const handleLogout = () => {
        localStorage.removeItem('token');
        router.push('/login');
    };

    return { isLoginPage, handleLogout, currentPageName };
  }
}
</script>
