function showTab(tab, el) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  if (el) el.classList.add('active');
  document.getElementById('basic-tab').style.display = 'none';
  document.getElementById('advanced-tab').style.display = 'none';
  document.getElementById('control-tab').style.display = 'none';
  document.getElementById(tab + '-tab').style.display = 'block';
}

function selectPersonality(el, personality) {
  document.querySelectorAll('.personality-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
  document.getElementById('personality').value = personality;
}

function sendCmd(cmd) {
  fetch('/' + cmd);
}

function setMode(mode) {
  fetch('/mode_' + mode);
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('mode_' + mode).classList.add('active');
}

function showStatus(msg, isError) {
  const el = document.getElementById('status-toast');
  el.textContent = msg;
  el.className = 'status-toast show ' + (isError ? 'error' : 'success');
  setTimeout(() => el.className = 'status-toast', 3000);
}

// 连接家里 WiFi
function connectWiFi() {
  const ssid = document.getElementById('home_wifi_ssid').value;
  const password = document.getElementById('home_wifi_password').value;

  if (!ssid) {
    showStatus('请输入 WiFi 名称', true);
    return;
  }

  showStatus('正在连接 WiFi...', false);

  fetch('/api/wifi/connect', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ssid: ssid, password: password})
  })
  .then(r => r.json())
  .then(res => {
    if (res.success) {
      showStatus('WiFi 连接成功！IP: ' + res.ip, false);
      updateWiFiStatus('已连接: ' + ssid + ' (' + res.ip + ')');
    } else {
      showStatus('连接失败: ' + res.message, true);
      updateWiFiStatus('连接失败');
    }
  })
  .catch(err => {
    showStatus('请求失败: ' + err, true);
  });
}

// 更新 WiFi 状态显示
function updateWiFiStatus(text) {
  const statusEl = document.getElementById('wifi-status-text');
  if (statusEl) {
    statusEl.textContent = text;
  }
}

// 获取 WiFi 状态
function getWiFiStatus() {
  fetch('/api/wifi/status')
    .then(r => r.json())
    .then(res => {
      if (res.success) {
        const status = res.status;
        if (status.connected) {
          updateWiFiStatus('已连接: ' + status.ssid + ' (' + status.ip + ')');
          document.getElementById('home_wifi_ssid').value = status.ssid || '';
        } else {
          updateWiFiStatus('未连接 - 请连接 WiFi 以使用语音功能');
        }
      }
    })
    .catch(err => console.log('获取 WiFi 状态失败:', err));
}

// 扫描 WiFi 列表
function scanWiFi() {
  const listEl = document.getElementById('wifi-list');
  listEl.innerHTML = '<div style="padding: 16px; text-align: center; color: var(--text-secondary);">正在搜索...</div>';

  fetch('/api/wifi/scan')
    .then(r => r.json())
    .then(res => {
      if (res.success && res.networks && res.networks.length > 0) {
        renderWiFiList(res.networks);
      } else {
        listEl.innerHTML = '<div style="padding: 16px; text-align: center; color: var(--text-secondary);">未找到 WiFi 网络</div>';
      }
    })
    .catch(err => {
      listEl.innerHTML = '<div style="padding: 16px; text-align: center; color: var(--danger);">搜索失败: ' + err + '</div>';
    });
}

// 渲染 WiFi 列表
function renderWiFiList(networks) {
  const listEl = document.getElementById('wifi-list');
  let html = '';

  networks.forEach(net => {
    // 信号强度图标
    let signalIcon = '📶';
    if (net.rssi < -80) signalIcon = '📡';  // 弱
    else if (net.rssi < -60) signalIcon = '📶'; // 中
    else signalIcon = '📶'; // 强

    // 加密图标
    const lockIcon = net.security > 0 ? '🔒' : '🔓';

    html += `
      <div onclick="selectWiFi('${net.ssid}')" style="padding: 12px 16px; border-bottom: 1px solid rgba(255,255,255,0.05); cursor: pointer; display: flex; align-items: center; justify-content: space-between; transition: background 0.2s;" onmouseover="this.style.background='rgba(255,255,255,0.05)'" onmouseout="this.style.background='transparent'">
        <div style="display: flex; align-items: center; gap: 10px;">
          <span style="font-size: 18px;">${signalIcon}</span>
          <div>
            <div style="font-size: 14px; font-weight: 500;">${net.ssid}</div>
            <div style="font-size: 11px; color: var(--text-secondary);">信道 ${net.channel} ${lockIcon}</div>
          </div>
        </div>
        <span style="font-size: 12px; color: var(--text-secondary);">${net.rssi}dBm</span>
      </div>
    `;
  });

  listEl.innerHTML = html;
}

// 选择 WiFi
function selectWiFi(ssid) {
  document.getElementById('home_wifi_ssid').value = ssid;
  showStatus('已选择: ' + ssid, false);
}

function saveBasicConfig() {
  const data = {
    voice_enabled: document.getElementById('voice_enabled').checked,
    llm_enabled: document.getElementById('llm_enabled').checked,
    tts_enabled: document.getElementById('tts_enabled').checked,
    asr_enabled: document.getElementById('asr_enabled').checked,
    personality: document.getElementById('personality').value,
    wake_words: document.getElementById('wake_words').value
  };
  fetch('/api/config/basic', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
  }).then(r => r.json()).then(res => {
    showStatus(res.message || '保存成功', !res.success);
  }).catch(err => {
    showStatus('保存失败: ' + err, true);
  });
}

function saveAdvancedConfig() {
  const data = {
    llm_api_type: document.getElementById('llm_api_type').value,
    llm_api_key: document.getElementById('llm_api_key').value,
    llm_api_url: document.getElementById('llm_api_url').value,
    llm_model: document.getElementById('llm_model').value,
    tts_api_type: document.getElementById('tts_api_type').value,
    tts_voice: document.getElementById('tts_voice').value,
    asr_api_key: document.getElementById('asr_api_key').value,
    asr_secret_key: document.getElementById('asr_secret_key').value,
    weather_api_key: document.getElementById('weather_api_key').value,
    default_city: document.getElementById('default_city').value,
    pin_motor_lf: parseInt(document.getElementById('pin_motor_lf').value),
    pin_motor_rf: parseInt(document.getElementById('pin_motor_rf').value),
    pin_oled_sda: parseInt(document.getElementById('pin_oled_sda').value),
    pin_oled_scl: parseInt(document.getElementById('pin_oled_scl').value)
  };
  fetch('/api/config/advanced', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
  }).then(r => r.json()).then(res => {
    showStatus(res.message || '保存成功', !res.success);
  }).catch(err => {
    showStatus('保存失败: ' + err, true);
  });
}

// 页面加载时获取当前配置
fetch('/api/config/current')
  .then(r => r.json())
  .then(config => {
    if (config.personality) document.getElementById('personality').value = config.personality;
    if (config.wake_words) document.getElementById('wake_words').value = config.wake_words;
    if (config.llm_api_type) document.getElementById('llm_api_type').value = config.llm_api_type;
    if (config.llm_model) document.getElementById('llm_model').value = config.llm_model;
    if (config.tts_api_type) document.getElementById('tts_api_type').value = config.tts_api_type;
    if (config.tts_voice) document.getElementById('tts_voice').value = config.tts_voice;
    if (config.default_city) document.getElementById('default_city').value = config.default_city;
    if (config.pin_motor_lf !== undefined) document.getElementById('pin_motor_lf').value = config.pin_motor_lf;
    if (config.pin_motor_rf !== undefined) document.getElementById('pin_motor_rf').value = config.pin_motor_rf;
    if (config.pin_oled_sda !== undefined) document.getElementById('pin_oled_sda').value = config.pin_oled_sda;
    if (config.pin_oled_scl !== undefined) document.getElementById('pin_oled_scl').value = config.pin_oled_scl;
    document.getElementById('voice_enabled').checked = config.voice_enabled !== false;
    document.getElementById('llm_enabled').checked = config.llm_enabled !== false;
    document.getElementById('tts_enabled').checked = config.tts_enabled !== false;
    document.getElementById('asr_enabled').checked = config.asr_enabled !== false;
  })
  .catch(err => console.log('获取配置失败:', err));

// 页面加载时获取 WiFi 状态
getWiFiStatus();
