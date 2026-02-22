<template>
  <div>
    <div style="margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
             <h2>文件管理</h2>
             <div>
                <span style="margin-right: 10px; font-weight: bold; color: #606266;">当前项目:</span>
                <el-select v-model="currentProjectId" placeholder="请选择项目" style="width: 200px; margin-right: 20px;" @change="handleProjectChange">
                    <el-option label="全部项目" :value="null" />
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
             <div>
                 <el-upload
                    class="upload-demo"
                    action="#"
                    :http-request="uploadFile"
                    :show-file-list="false"
                    accept=".txt,.docx,.pdf"
                    :disabled="uploading || !currentProjectId"
                >
                    <el-tooltip :disabled="!!currentProjectId" content="请先选择具体项目再上传" placement="top">
                        <el-button type="primary" icon="Upload" :loading="uploading" :disabled="!currentProjectId">上传需求文件 (Word/PDF/Txt)</el-button>
                    </el-tooltip>
                </el-upload>
             </div>
             <div>
                <el-input v-model="searchKeyword" placeholder="搜索文件名" style="width: 200px; margin-right: 10px;" @keyup.enter="fetchFiles" clearable @clear="fetchFiles">
                    <template #append>
                        <el-button icon="Search" @click="fetchFiles" />
                    </template>
                </el-input>
             </div>
        </div>
    </div>
    
    <el-card>
        <el-table :data="files" style="width: 100%" v-loading="loading" stripe border>
            <el-table-column prop="id" label="ID" width="80" sortable />
            <el-table-column prop="project_name" label="项目名称" width="150" sortable />
            <el-table-column prop="filename" label="文件名" min-width="250">
                <template #default="scope">
                    <el-icon><Document /></el-icon>
                    <span style="margin-left: 8px">{{ scope.row.filename }}</span>
                </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="120">
                <template #default="scope">
                    <el-tag :type="scope.row.status === '已生成' ? 'success' : 'info'">
                        {{ scope.row.status }}
                    </el-tag>
                </template>
            </el-table-column>
            <el-table-column prop="uploaded_at" label="上传时间" width="200" sortable>
                 <template #default="scope">
                    {{ $formatDate(scope.row.uploaded_at) }}
                </template>
            </el-table-column>
            <el-table-column label="操作" width="280" fixed="right">
                <template #default="scope">
                    <el-button type="primary" size="small" @click="downloadFile(scope.row)">
                        下载
                    </el-button>
                    <el-button type="success" size="small" @click="generateRequirement(scope.row)" :loading="scope.row.generating">
                        生成需求
                    </el-button>
                    <el-popconfirm title="确定删除此文件吗？" @confirm="deleteFile(scope.row.id)">
                        <template #reference>
                            <el-button type="danger" size="small">删除</el-button>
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
                @size-change="fetchFiles"
                @current-change="fetchFiles"
            />
        </div>
    </el-card>
  </div>
</template>
<script>
const { ref, reactive, onMounted } = Vue;

export default {
    setup() {
        const projects = ref([]);
        const currentProjectId = ref(null);
        const files = ref([]);
        const loading = ref(false);
        const uploading = ref(false);
        
        // Pagination & Search
        const currentPage = ref(1);
        const pageSize = ref(10);
        const total = ref(0);
        const searchKeyword = ref('');

        const fetchProjects = async () => {
            try {
                const token = localStorage.getItem('token');
                const res = await axios.get('/api/v1/projects/', {
                    headers: { Authorization: `Bearer ${token}` }
                });
                projects.value = res.data;
                // Default to "All Projects" (null) and fetch
                fetchFiles();
            } catch (e) {
                ElementPlus.ElMessage.error('加载项目列表失败');
            }
        };

        const handleProjectChange = () => {
            currentPage.value = 1;
            fetchFiles();
        };

        const fetchFiles = async () => {
            loading.value = true;
            try {
                const token = localStorage.getItem('token');
                const skip = (currentPage.value - 1) * pageSize.value;
                const params = {
                    project_id: currentProjectId.value || undefined,
                    skip: skip,
                    limit: pageSize.value,
                    keyword: searchKeyword.value || undefined
                };
                
                const res = await axios.get('/api/v1/files/', {
                    headers: { Authorization: `Bearer ${token}` },
                    params: params
                });
                files.value = res.data.map(f => ({ ...f, generating: false }));
                total.value = res.data.length < pageSize.value ? (currentPage.value - 1) * pageSize.value + res.data.length : 1000; 
                
            } catch (e) {
                ElementPlus.ElMessage.error('加载文件失败');
            } finally {
                loading.value = false;
            }
        };

        const downloadFile = async (file) => {
            try {
                const token = localStorage.getItem('token');
                const response = await axios.get(`/api/v1/files/${file.id}/download`, {
                    headers: { Authorization: `Bearer ${token}` },
                    responseType: 'blob'
                });
                const url = window.URL.createObjectURL(new Blob([response.data]));
                const link = document.createElement('a');
                link.href = url;
                link.setAttribute('download', file.filename);
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                window.URL.revokeObjectURL(url);
            } catch (e) {
                console.error('Download failed:', e);
                ElementPlus.ElMessage.error('下载失败');
            }
        };

        const uploadFile = async (options) => {
            if (!currentProjectId.value) {
                ElementPlus.ElMessage.warning('请先选择一个项目');
                return;
            }
            uploading.value = true;
            const formData = new FormData();
            formData.append('file', options.file);
            formData.append('project_id', currentProjectId.value);
            
            try {
                const token = localStorage.getItem('token');
                await axios.post('/api/v1/files/upload', formData, {
                    headers: { 
                        Authorization: `Bearer ${token}`,
                        'Content-Type': 'multipart/form-data'
                    }
                });
                ElementPlus.ElMessage.success('文件上传成功');
                fetchFiles();
            } catch (e) {
                ElementPlus.ElMessage.error('文件上传失败');
            } finally {
                uploading.value = false;
            }
        };

        const deleteFile = async (id) => {
            try {
                const token = localStorage.getItem('token');
                await axios.delete(`/api/v1/files/${id}`, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('文件删除成功');
                fetchFiles();
            } catch (e) {
                ElementPlus.ElMessage.error('文件删除失败');
            }
        };

        const generateRequirement = async (row) => {
            row.generating = true;
            try {
                const token = localStorage.getItem('token');
                await axios.post(`/api/v1/files/${row.id}/generate-requirement`, {}, {
                    headers: { Authorization: `Bearer ${token}` }
                });
                ElementPlus.ElMessage.success('需求生成成功，请在需求列表中查看');
            } catch (e) {
                ElementPlus.ElMessage.error('需求生成失败');
            } finally {
                row.generating = false;
            }
        };

        onMounted(() => {
            fetchProjects();
        });

        return { 
            projects, currentProjectId, handleProjectChange,
            files, loading, uploading,
            currentPage, pageSize, total, searchKeyword,
            fetchFiles, downloadFile, uploadFile, deleteFile, generateRequirement
        };
    }
}
</script>