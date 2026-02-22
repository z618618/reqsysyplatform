import { options } from '/src/loader_options.js';
const { createRouter, createWebHashHistory } = VueRouter;
const { loadModule } = window['vue3-sfc-loader'];

const routes = [
    { path: '/', component: () => loadModule('/src/views/Home.vue', options) },
    { path: '/login', component: () => loadModule('/src/views/Login.vue', options) },
    { path: '/projects', component: () => loadModule('/src/views/ProjectList.vue', options) },
    { path: '/files', component: () => loadModule('/src/views/FileList.vue', options) },
    { path: '/requirements', component: () => loadModule('/src/views/RequirementList.vue', options) },
    { path: '/requirements/:id', component: () => loadModule('/src/views/RequirementDetail.vue', options) },
    { path: '/test-design', component: () => loadModule('/src/views/TestDesign.vue', options) },
    { path: '/test-plans', component: () => loadModule('/src/views/TestPlans.vue', options) },
    { path: '/llm-config', component: () => loadModule('/src/views/LLMConfig.vue', options) },
    { path: '/users', component: () => loadModule('/src/views/UserManagement.vue', options) },
];

const router = createRouter({
    history: createWebHashHistory(),
    routes,
});

router.beforeEach((to, from, next) => {
    const token = localStorage.getItem('token');
    if (to.path !== '/login' && !token) {
        next('/login');
    } else {
        next();
    }
});

export default router;
