// 在 CDN 环境下，Pinia 是全局变量
const { defineStore } = Pinia;

export const useAuthStore = defineStore('auth', {
    state: () => ({
        token: localStorage.getItem('token') || '',
        user: null
    }),
    actions: {
        setToken(token) {
            this.token = token;
            localStorage.setItem('token', token);
        },
        logout() {
            this.token = '';
            localStorage.removeItem('token');
        }
    }
});
