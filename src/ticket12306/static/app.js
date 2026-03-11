const { createApp, ref, reactive, computed, onMounted, onUnmounted, nextTick } = Vue;

const app = createApp({
  setup() {
    // ===== 状态 =====
    const currentTab = ref('login');
    const isLoggedIn = ref(false);
    const loading = ref(false);
    const logs = reactive([]);

    // 登录状态
    const qrImage = ref('');
    const qrUuid = ref('');
    const qrStatus = ref(''); // waiting/scanned/confirmed/expired
    const qrPolling = ref(null);

    // 查票
    const queryForm = reactive({
      train_date: '',
      from_station: '',
      to_station: '',
    });
    const queryResults = ref([]);
    const stationSuggestions = reactive({ from: [], to: [] });
    const showSuggestions = reactive({ from: false, to: false });

    // 任务
    const tasks = ref([]);
    const taskForm = reactive({
      name: '',
      from_station: '',
      to_station: '',
      train_date: '',
      train_numbers: '',
      seat_types: [],
      passengers: '',
      candidate_enabled: false,
    });

    // WebSocket
    let ws = null;

    // ===== 方法 =====

    // API 请求封装
    async function api(url, options = {}) {
      const resp = await fetch(url, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
      });
      return await resp.json();
    }

    // 添加日志
    function addLog(level, message) {
      logs.push({ time: new Date().toLocaleTimeString(), level, message });
      if (logs.length > 200) logs.splice(0, logs.length - 200);
      nextTick(() => {
        const panel = document.querySelector('.log-panel');
        if (panel) panel.scrollTop = panel.scrollHeight;
      });
    }

    // --- 登录 ---
    async function createQr() {
      loading.value = true;
      qrStatus.value = '';
      try {
        const res = await api('/api/auth/qr/create', { method: 'POST' });
        if (res.success) {
          qrImage.value = 'data:image/png;base64,' + res.data.image;
          qrUuid.value = res.data.uuid;
          qrStatus.value = 'waiting';
          addLog('INFO', '二维码已生成，请用 12306 APP 扫码');
          startQrPolling();
        } else {
          addLog('ERROR', '生成二维码失败: ' + res.message);
        }
      } catch (e) {
        addLog('ERROR', '请求失败: ' + e.message);
      }
      loading.value = false;
    }

    function startQrPolling() {
      stopQrPolling();
      qrPolling.value = setInterval(async () => {
        try {
          const res = await api('/api/auth/qr/status', {
            method: 'POST',
            body: JSON.stringify({ uuid: qrUuid.value }),
          });
          if (res.success) {
            qrStatus.value = res.data.status;
            if (res.data.status === 'scanned') {
              addLog('INFO', '已扫码，请在手机上确认');
            } else if (res.data.status === 'confirmed') {
              addLog('SUCCESS', '登录成功！');
              isLoggedIn.value = true;
              stopQrPolling();
              currentTab.value = 'query';
            } else if (res.data.status === 'expired') {
              addLog('WARNING', '二维码已过期，请重新生成');
              stopQrPolling();
            }
          }
        } catch (e) {
          // 忽略轮询错误
        }
      }, 1500);
    }

    function stopQrPolling() {
      if (qrPolling.value) {
        clearInterval(qrPolling.value);
        qrPolling.value = null;
      }
    }

    async function checkLoginStatus() {
      try {
        const res = await api('/api/auth/status');
        if (res.success && res.data.logged_in) {
          isLoggedIn.value = true;
          currentTab.value = 'query';
          addLog('INFO', '已检测到有效登录会话');
        }
      } catch (e) {}
    }

    async function logout() {
      await api('/api/auth/logout', { method: 'POST' });
      isLoggedIn.value = false;
      currentTab.value = 'login';
      addLog('INFO', '已登出');
    }

    // --- 查票 ---
    async function searchStations(type, keyword) {
      if (!keyword || keyword.length < 1) {
        stationSuggestions[type] = [];
        return;
      }
      try {
        const res = await api(`/api/query/stations?keyword=${encodeURIComponent(keyword)}`);
        if (res.success) {
          stationSuggestions[type] = res.data;
          showSuggestions[type] = res.data.length > 0;
        }
      } catch (e) {}
    }

    function selectStation(type, station) {
      if (type === 'from') queryForm.from_station = station.name;
      else queryForm.to_station = station.name;
      showSuggestions[type] = false;
    }

    async function queryTickets() {
      if (!queryForm.from_station || !queryForm.to_station || !queryForm.train_date) {
        addLog('WARNING', '请填写完整的查票信息');
        return;
      }
      loading.value = true;
      addLog('INFO', `查询 ${queryForm.from_station} → ${queryForm.to_station} ${queryForm.train_date}`);
      try {
        const res = await api('/api/query/tickets', {
          method: 'POST',
          body: JSON.stringify(queryForm),
        });
        if (res.success) {
          queryResults.value = res.data;
          addLog('INFO', `查询完成，共 ${res.data.length} 趟列车`);
        } else {
          addLog('ERROR', '查询失败: ' + res.message);
        }
      } catch (e) {
        addLog('ERROR', '查询异常: ' + e.message);
      }
      loading.value = false;
    }

    // --- 任务 ---
    async function createTask() {
      const data = {
        ...taskForm,
        train_numbers: taskForm.train_numbers ? taskForm.train_numbers.split(',').map(s => s.trim()).filter(Boolean) : [],
        passengers: taskForm.passengers ? taskForm.passengers.split(',').map(s => s.trim()).filter(Boolean) : [],
      };
      try {
        const res = await api('/api/tasks', {
          method: 'POST',
          body: JSON.stringify(data),
        });
        if (res.success) {
          addLog('SUCCESS', '任务创建成功: ' + data.name);
          await fetchTasks();
          // 重置表单
          Object.assign(taskForm, {
            name: '', from_station: '', to_station: '',
            train_date: '', train_numbers: '', seat_types: [],
            passengers: '', candidate_enabled: false,
          });
        } else {
          addLog('ERROR', '任务创建失败: ' + res.message);
        }
      } catch (e) {
        addLog('ERROR', '任务创建异常: ' + e.message);
      }
    }

    async function fetchTasks() {
      try {
        const res = await api('/api/tasks');
        if (res.success) tasks.value = res.data || [];
      } catch (e) {}
    }

    async function controlTask(taskId, action) {
      try {
        await api(`/api/tasks/${taskId}/${action}`, { method: 'POST' });
        await fetchTasks();
      } catch (e) {}
    }

    async function deleteTask(taskId) {
      try {
        await api(`/api/tasks/${taskId}`, { method: 'DELETE' });
        await fetchTasks();
      } catch (e) {}
    }

    // --- WebSocket ---
    function connectWs() {
      const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${protocol}//${location.host}/ws`);

      ws.onopen = () => addLog('INFO', 'WebSocket 已连接');
      ws.onclose = () => {
        addLog('WARNING', 'WebSocket 断开，3 秒后重连...');
        setTimeout(connectWs, 3000);
      };
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'log') {
            logs.push(msg.data);
            if (logs.length > 200) logs.splice(0, logs.length - 200);
          } else if (msg.type === 'task_update') {
            fetchTasks();
          } else if (msg.type === 'ticket_found') {
            addLog('SUCCESS', `发现车票！${msg.data.train_code} ${msg.data.seat_type}`);
          }
        } catch (e) {}
      };
    }

    // 座位是否有票
    function isSeatAvailable(count) {
      return count && count !== '无' && count !== '0' && count !== '--' && count !== '*';
    }

    // ===== 生命周期 =====
    onMounted(() => {
      // 设置默认日期为明天
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      queryForm.train_date = tomorrow.toISOString().split('T')[0];

      checkLoginStatus();
      connectWs();
    });

    onUnmounted(() => {
      stopQrPolling();
      if (ws) ws.close();
    });

    return {
      currentTab, isLoggedIn, loading, logs,
      qrImage, qrStatus,
      queryForm, queryResults, stationSuggestions, showSuggestions,
      tasks, taskForm,
      createQr, logout,
      searchStations, selectStation, queryTickets,
      createTask, fetchTasks, controlTask, deleteTask,
      isSeatAvailable,
    };
  },
});

app.mount('#app');
