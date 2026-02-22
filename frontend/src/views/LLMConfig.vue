<template>
  <div>
    <h2>大模型配置管理</h2>
    <div class="config-container">
        <el-tabs v-model="activeTab" type="border-card">
            <!-- 配置页签 -->
            <el-tab-pane label="模型参数配置" name="config">
                <el-form :model="configForm" label-width="120px" v-loading="loadingConfig">
                    <el-form-item label="API Key">
                        <el-input v-model="configForm.api_key" type="password" show-password placeholder="请输入 DashScope API Key (留空则使用默认配置)" />
                        <div class="tip">当前状态: {{ currentStatus.api_key }}</div>
                    </el-form-item>
                    <el-form-item label="模型名称 (Model Name)">
                        <el-input v-model="configForm.model" placeholder="例如: qwen-turbo, qwen-plus" />
                        <div class="tip">当前状态: {{ currentStatus.model }}</div>
                    </el-form-item>
                    <el-form-item label="模型地址 (Base URL)">
                        <el-input v-model="configForm.base_url" placeholder="例如: https://api.openai.com/v1 (可选，用于 OpenAI 兼容接口)" clearable />
                        <div class="tip">当前状态: {{ currentStatus.base_url || '未配置 (默认 DashScope)' }}</div>
                        <div class="form-tip" style="font-size: 12px; color: #E6A23C; margin-top: 5px;">
                            如果是使用阿里云 DashScope 接口，请保持为空；如果是 OpenAI 兼容接口，请填写完整的 Base URL。
                        </div>
                    </el-form-item>
                    <el-form-item>
                        <el-button type="primary" @click="saveConfig" :loading="saving">保存配置</el-button>
                    </el-form-item>
                </el-form>
            </el-tab-pane>
            
            <!-- 提示词页签 -->
            <el-tab-pane label="系统提示词" name="prompts">
                <div v-loading="loadingPrompts" class="prompts-container">
                    <el-tabs v-model="activePromptTab" tab-position="left" class="prompt-tabs">
                        <el-tab-pane v-for="(prompts, category) in systemPrompts" :key="category" :label="category" :name="category">
                            <div class="prompt-content-wrapper">
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
                                    <h3 style="margin: 0; border-left: 4px solid #409EFF; padding-left: 10px;">{{ category }} 提示词配置</h3>
                                    <el-button type="primary" icon="Check" @click="savePrompt(category)" :loading="savingPrompt">保存该分类</el-button>
                                </div>
                                
                                <div style="margin-bottom: 25px;">
                                    <div style="font-weight: bold; margin-bottom: 10px; color: #303133; display: flex; align-items: center;">
                                        <el-icon style="margin-right: 8px; color: #409EFF;"><Setting /></el-icon>
                                        System Prompt (系统级指令)
                                    </div>
                                    <el-input 
                                        v-model="prompts.SYSTEM" 
                                        type="textarea" 
                                        :autosize="{ minRows: 5 }"
                                        placeholder="请输入系统级指令..."
                                        style="font-family: 'Consolas', 'Monaco', monospace;"
                                    />
                                    <div class="tip" style="margin-top: 5px; font-size: 12px; color: #909399;">定义 AI 的角色、行为准则和输出格式约束。</div>
                                </div>
                                
                                <div style="margin-bottom: 20px;">
                                    <div style="font-weight: bold; margin-bottom: 10px; color: #303133; display: flex; align-items: center;">
                                        <el-icon style="margin-right: 8px; color: #67C23A;"><User /></el-icon>
                                        User Prompt (用户级模板)
                                    </div>
                                    <el-input 
                                        v-model="prompts.USER" 
                                        type="textarea" 
                                        :autosize="{ minRows: 10 }"
                                        placeholder="请输入用户级模板..."
                                        style="font-family: 'Consolas', 'Monaco', monospace;"
                                    />
                                    <div class="tip" style="margin-top: 5px; font-size: 12px; color: #909399;">定义具体的任务描述。可以使用 {content}, {cases} 等占位符，系统会自动替换。</div>
                                </div>
                            </div>
                        </el-tab-pane>
                    </el-tabs>
                </div>
            </el-tab-pane>

            <!-- 测试页签 -->
            <el-tab-pane label="连接测试" name="test">
                <div style="margin-bottom: 15px;">
                    <el-alert title="测试将使用当前已保存的配置进行一次实际调用。如果修改了配置，请先在“模型参数配置”页签保存。" type="info" show-icon :closable="false" />
                </div>

                <div class="chat-container">
                    <div class="chat-header">
                        <div class="chat-title">
                            <el-icon><ChatDotRound /></el-icon>
                            <span>测试对话窗</span>
                        </div>
                        <el-button size="small" @click="clearHistory" :disabled="chatHistory.length === 0" plain>清空记录</el-button>
                    </div>

                    <!-- 聊天内容显示区域 -->
                    <div class="chat-messages" ref="messageContainer">
                        <div v-if="chatHistory.length === 0" class="empty-chat">
                            暂无对话记录，请输入测试 Prompt 开始测试
                        </div>
                        <div v-for="(msg, index) in chatHistory" :key="index" :class="['message-row', msg.role === 'user' ? 'user-row' : 'smart-row']">
                            <div class="avatar">{{ msg.role === 'user' ? '用' : '智' }}</div>
                            <div class="message-content">
                                <div class="message-bubble">
                                    <div v-if="msg.role === 'ai' && msg.loading" class="typing-dots">
                                        <span>.</span><span>.</span><span>.</span>
                                    </div>
                                    <div v-else style="white-space: pre-wrap;">{{ msg.content }}</div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- 发送内容区域（底部） -->
                    <div class="chat-input-area">
                        <el-input 
                            v-model="testPrompt" 
                            type="textarea" 
                            :rows="3" 
                            placeholder="输入测试指令，例如：Hello, who are you? (Ctrl+Enter 发送)" 
                            @keydown.ctrl.enter="testConnection"
                            :disabled="testing"
                        />
                        <div class="input-actions">
                            <el-button type="success" @click="testConnection" :loading="testing" icon="Promotion">
                                发送指令
                            </el-button>
                        </div>
                    </div>
                </div>
            </el-tab-pane>
        </el-tabs>
    </div>
  </div>
</template>

<script>
const { ref, reactive, onMounted, nextTick } = Vue;

export default {
    setup() {
        const activeTab = ref('config');
        const activePromptTab = ref('需求分析');
        const configForm = reactive({
            api_key: '',
            model: 'qwen-turbo',
            base_url: ''
        });
        const currentStatus = reactive({
            api_key: '加载中...',
            model: '加载中...',
            base_url: '加载中...'
        });
        const loadingConfig = ref(false);
        const loadingPrompts = ref(false);
        const saving = ref(false);
        const savingPrompt = ref(false);
        const systemPrompts = ref({});
        
        const testPrompt = ref('Hello, are you working?');
        const testing = ref(false);
        const chatHistory = ref([]);
        const messageContainer = ref(null);

        const scrollToBottom = async () => {
            await nextTick();
            if (messageContainer.value) {
                messageContainer.value.scrollTop = messageContainer.value.scrollHeight;
            }
        };

        const clearHistory = () => {
            chatHistory.value = [];
        };

        const fetchConfig = async () => {
            loadingConfig.value = true;
            try {
                const token = localStorage.getItem('token');
                // 1. Get Masked Status
                const statusRes = await axios.get('/api/v1/system/llm/current-config', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                currentStatus.api_key = statusRes.data.api_key;
                currentStatus.model = statusRes.data.model;
                currentStatus.base_url = statusRes.data.base_url;
                
                // 2. Get Edit Values
                const configRes = await axios.get('/api/v1/system/config', {
                     headers: { Authorization: `Bearer ${token}` }
                });
                
                const apiKeyCfg = configRes.data.find(c => c.key === 'DASHSCOPE_API_KEY');
                const modelCfg = configRes.data.find(c => c.key === 'LLM_MODEL');
                const baseUrlCfg = configRes.data.find(c => c.key === 'LLM_BASE_URL');
                
                if (apiKeyCfg) configForm.api_key = apiKeyCfg.value; 
                if (modelCfg) configForm.model = modelCfg.value;
                if (baseUrlCfg) configForm.base_url = baseUrlCfg.value;

            } catch (e) {
                ElementPlus.ElMessage.error('加载配置失败');
            } finally {
                loadingConfig.value = false;
            }
        };

        const saveConfig = async () => {
            saving.value = true;
            try {
                const token = localStorage.getItem('token');
                // Save API Key
                if (configForm.api_key) {
                    await axios.post('/api/v1/system/config', {
                        key: 'DASHSCOPE_API_KEY',
                        value: configForm.api_key,
                        description: 'DashScope API Key'
                    }, { headers: { Authorization: `Bearer ${token}` } });
                }
                
                // Save Model
                if (configForm.model) {
                    await axios.post('/api/v1/system/config', {
                        key: 'LLM_MODEL',
                        value: configForm.model,
                        description: 'LLM Model Name'
                    }, { headers: { Authorization: `Bearer ${token}` } });
                }

                // Save Base URL (Can be empty)
                await axios.post('/api/v1/system/config', {
                    key: 'LLM_BASE_URL',
                    value: configForm.base_url || '',
                    description: 'LLM Base URL (Optional for OpenAI compatible)'
                }, { headers: { Authorization: `Bearer ${token}` } });
                
                ElementPlus.ElMessage.success('配置已保存');
                fetchConfig(); // Refresh status
            } catch (e) {
                ElementPlus.ElMessage.error('保存失败');
            } finally {
                saving.value = false;
            }
        };

        const savePrompt = async (category) => {
            savingPrompt.value = true;
            try {
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/system/prompts', {
                    category: category,
                    prompts: systemPrompts.value[category]
                }, { headers: { Authorization: `Bearer ${token}` } });
                ElementPlus.ElMessage.success(`${category} 提示词已保存`);
            } catch (e) {
                console.error('Failed to save prompt:', e);
                ElementPlus.ElMessage.error('保存失败');
            } finally {
                savingPrompt.value = false;
            }
        };

        const testConnection = async () => {
            if (!testPrompt.value) return;
            
            const userMsg = testPrompt.value;
            testPrompt.value = '';
            
            // Add user message
            chatHistory.value.push({
                role: 'user',
                content: userMsg
            });
            
            // Add loading AI message
            const aiMsgIndex = chatHistory.value.length;
            chatHistory.value.push({
                role: 'ai',
                content: '',
                loading: true
            });
            
            testing.value = true;
            scrollToBottom();

            try {
                const token = localStorage.getItem('token');
                const res = await axios.post('/api/v1/system/llm/test', {
                    api_key: configForm.api_key,
                    model: configForm.model,
                    base_url: configForm.base_url,
                    prompt: userMsg
                }, { headers: { Authorization: `Bearer ${token}` } });
                
                if (res.data.success) {
                    chatHistory.value[aiMsgIndex].content = res.data.response;
                    chatHistory.value[aiMsgIndex].loading = false;
                    ElementPlus.ElMessage.success('测试成功');
                } else {
                    chatHistory.value[aiMsgIndex].content = "Error: " + res.data.error;
                    chatHistory.value[aiMsgIndex].loading = false;
                    ElementPlus.ElMessage.error('测试失败');
                }
            } catch (e) {
                chatHistory.value[aiMsgIndex].content = "Request Failed: " + (e.response?.data?.detail || e.message);
                chatHistory.value[aiMsgIndex].loading = false;
                ElementPlus.ElMessage.error('请求失败');
            } finally {
                testing.value = false;
                scrollToBottom();
            }
        };

        const fetchPrompts = async () => {
            loadingPrompts.value = true;
            try {
                const token = localStorage.getItem('token');
                const response = await axios.get('/api/v1/system/prompts', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                systemPrompts.value = response.data;
            } catch (e) {
                console.error('Failed to fetch prompts:', e);
            } finally {
                loadingPrompts.value = false;
            }
        };

        onMounted(() => {
            fetchConfig();
            fetchPrompts();
        });

        return {
            activeTab,
            activePromptTab,
            configForm,
            currentStatus,
            loadingConfig,
            loadingPrompts,
            saving,
            savingPrompt,
            systemPrompts,
            testPrompt,
            testing,
            chatHistory,
            messageContainer,
            fetchConfig,
            saveConfig,
            savePrompt,
            testConnection,
            clearHistory
        };
    }
}
</script>

<style scoped>
.config-container { max-width: 1000px; margin: 0 auto; }
.tip { font-size: 12px; color: #909399; margin-top: 5px; }

.prompts-container {
    height: calc(100vh - 280px);
    overflow: hidden;
}

.prompt-tabs {
    height: 100%;
    border: 1px solid #ebeef5;
    border-radius: 4px;
}

.prompt-tabs :deep(.el-tabs__content),
.prompt-tabs :deep(.el-tab-pane) {
    height: 100%;
}

.prompt-content-wrapper {
    padding: 20px 30px 40px;
    height: 100%;
    overflow-y: auto;
    box-sizing: border-box;
}

.prompt-content-wrapper :deep(.el-textarea__inner) {
    line-height: 1.6;
    padding: 12px;
}

/* Chat Window Styles */
.chat-container {
    display: flex;
    flex-direction: column;
    height: 400px;
    border: 1px solid #dcdfe6;
    border-radius: 8px;
    background: #f9f9f9;
}

.chat-header {
    padding: 10px 15px;
    background: #fff;
    border-bottom: 1px solid #dcdfe6;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

.chat-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: bold;
    color: #606266;
}

.chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 15px;
}

.empty-chat {
    text-align: center;
    color: #909399;
    margin-top: 50px;
    font-size: 14px;
}

.message-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    max-width: 85%;
}

.user-row {
    align-self: flex-end;
    flex-direction: row-reverse;
}

.smart-row {
    align-self: flex-start;
}

.avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #409EFF;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    font-size: 14px;
    flex-shrink: 0;
}

.smart-row .avatar {
    background-color: #67C23A;
    color: white;
}

.message-bubble {
    padding: 10px 15px;
    border-radius: 12px;
    font-size: 14px;
    line-height: 1.6;
    position: relative;
    word-break: break-word;
}

.user-row .message-bubble {
    background-color: #409EFF;
    color: white;
    border-top-right-radius: 2px;
}

.smart-row .message-bubble {
    background-color: #f0f9eb;
    color: #303133;
    border: 1px solid #e1f3d8;
    border-top-left-radius: 2px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}

.chat-input-area {
    padding: 20px;
    background: white;
    border-top: 1px solid #dcdfe6;
    border-bottom-left-radius: 8px;
    border-bottom-right-radius: 8px;
}

.input-actions {
    margin-top: 10px;
    display: flex;
    justify-content: flex-end;
}

/* Typing animation */
.typing-dots span {
    animation: blink 1.4s infinite both;
    font-size: 20px;
    font-weight: bold;
}
.typing-dots span:nth-child(2) { animation-delay: .2s; }
.typing-dots span:nth-child(3) { animation-delay: .4s; }

@keyframes blink {
    0% { opacity: .2; }
    20% { opacity: 1; }
    100% { opacity: .2; }
}
</style>
