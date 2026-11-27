/* ============ 小智平台原型 · 交互演示脚本 ============ */
(function () {
  // toast
  window.toast = function (msg) {
    var el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.className = 'toast';
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(window.__toastTimer);
    window.__toastTimer = setTimeout(function () { el.classList.remove('show'); }, 1800);
  };

  // 侧边栏高亮
  var page = document.body.getAttribute('data-page');
  document.querySelectorAll('.nav a').forEach(function (a) {
    if (a.getAttribute('data-page') === page) a.classList.add('active');
  });

  // 通用演示点击
  document.querySelectorAll('[data-demo]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      e.preventDefault();
      toast(el.getAttribute('data-demo'));
    });
  });

  // 登录/注册切换
  var switchBtn = document.getElementById('auth-switch');
  if (switchBtn) {
    switchBtn.addEventListener('click', function (e) {
      e.preventDefault();
      var title = document.getElementById('auth-title');
      var submit = document.getElementById('auth-submit');
      var isLogin = title.textContent.indexOf('登录') >= 0;
      title.textContent = isLogin ? '注册小智账号' : '欢迎回来';
      document.querySelector('.sub').textContent = isLogin
        ? '创建账号，开启 AI 智能生活助理之旅'
        : '登录小智智能生活助理平台';
      submit.textContent = isLogin ? '注 册' : '登 录';
      toast('原型交互演示：已切换到' + (isLogin ? '注册' : '登录') + '页');
    });
  }
  var submitBtn = document.getElementById('auth-submit');
  if (submitBtn) {
    submitBtn.addEventListener('click', function () {
      toast('原型演示：提交成功（登录/注册功能将在开发阶段实现）');
      setTimeout(function () { location.href = 'user-chat.html'; }, 900);
    });
  }
  var adminSubmit = document.getElementById('admin-submit');
  if (adminSubmit) {
    adminSubmit.addEventListener('click', function () {
      toast('原型演示：管理员登录成功');
      setTimeout(function () { location.href = 'admin-dashboard.html'; }, 900);
    });
  }

  // 对话页
  var sendBtn = document.getElementById('send-btn');
  var chatInput = document.getElementById('chat-input');
  if (sendBtn && chatInput) {
    var replies = [
      '已为你查到天气：杭州当前天气 Sunny，气温 20℃（体感 19℃），湿度 42%，风速 5 km/h。',
      '好的，记下这条待办：#3 晚上 8 点复习《软件工程》第三章。',
      '计算结果：356 × 24 + 1000 = 9544。',
      '已保存笔记《学习心得》，随时可以让我读给你听～'
    ];
    var replyIndex = 0;
    function send() {
      var text = chatInput.value.trim();
      if (!text) { toast('请先输入消息'); return; }
      chatInput.value = '';
      var scroll = document.getElementById('chat-scroll');
      var userBubble = document.createElement('div');
      userBubble.className = 'bubble user';
      userBubble.textContent = text;
      scroll.appendChild(userBubble);
      setTimeout(function () {
        var tool = document.createElement('div');
        tool.className = 'tool-card';
        tool.innerHTML = '🔧 工具调用：<b>get_weather(city=杭州)</b> —— 经 MCP 工具服务器执行，耗时 320ms';
        scroll.appendChild(tool);
        var aiBubble = document.createElement('div');
        aiBubble.className = 'bubble ai';
        aiBubble.textContent = replies[replyIndex % replies.length];
        replyIndex++;
        scroll.appendChild(aiBubble);
        scroll.scrollTop = scroll.scrollHeight;
      }, 650);
      scroll.scrollTop = scroll.scrollHeight;
    }
    sendBtn.addEventListener('click', send);
    chatInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') send(); });
    document.querySelectorAll('.chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        chatInput.value = chip.textContent;
        send();
      });
    });
    document.querySelectorAll('.conv-item').forEach(function (item) {
      item.addEventListener('click', function () {
        document.querySelectorAll('.conv-item').forEach(function (i) { i.classList.remove('active'); });
        item.classList.add('active');
        toast('原型演示：已切换会话「' + item.textContent.trim() + '」');
      });
    });
  }

  // 待办勾选
  document.querySelectorAll('.list-item .check').forEach(function (check) {
    check.addEventListener('click', function () {
      var item = check.closest('.list-item');
      item.classList.toggle('done');
      toast(item.classList.contains('done') ? '已标记完成，太棒了！' : '已恢复为未完成');
    });
  });

  // 笔记页签
  document.querySelectorAll('[data-tab]').forEach(function (tab) {
    tab.addEventListener('click', function () {
      document.querySelectorAll('[data-tab]').forEach(function (t) { t.classList.remove('active'); });
      tab.classList.add('active');
      document.querySelectorAll('.tab-pane').forEach(function (p) { p.style.display = 'none'; });
      var target = document.getElementById(tab.getAttribute('data-tab'));
      if (target) target.style.display = 'block';
    });
  });

  // 出行规划生成
  var genBtn = document.getElementById('gen-plan');
  if (genBtn) {
    genBtn.addEventListener('click', function () {
      var city = document.getElementById('plan-city').value.trim() || '杭州';
      var days = document.getElementById('plan-days').value || '3';
      var out = document.getElementById('plan-result');
      out.style.display = 'block';
      out.innerHTML =
        '<div class=card><div class=card-head><h3>「' + city + ' ' + days + ' 日游」出行计划</h3>' +
        '<span class=badge badge-info>AI 生成</span></div><div class=card-body>' +
        '<p class=muted small>基于 ' + city + ' 未来 ' + days + ' 天天气预报自动生成</p>' +
        '<p class=mt>第 1 天（2026-11-27）：9℃ ~ 20℃，上午游览城市地标，下午品尝当地美食；</p>' +
        '<p>第 2 天（2026-11-28）：8℃ ~ 17℃，上午参观博物馆，下午体验手作市集；</p>' +
        '<p>第 3 天（2026-11-29）：5℃ ~ 16℃，自由活动，返程前购买伴手礼。</p>' +
        '<p class=mt><span class=badge badge-warning>穿着建议</span> 温度舒适，长袖加薄外套即可。</p>' +
        '</div></div>';
      toast('原型演示：已为你生成 ' + city + ' 出行计划');
    });
  }

  // 后台筛选等按钮
  document.querySelectorAll('.table .btn').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      toast('原型演示：执行「' + btn.textContent.trim() + '」操作');
    });
  });
})();