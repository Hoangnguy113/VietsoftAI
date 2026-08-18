/* ==========================================================================
 * admin.js — TRUNG TAM QUAN TRI (ban web)
 * Doi ung 1-1 voi admin_center.py (AdminCenterWidget) trong phan mem PyQt5.
 * Ca hai doc/ghi CUNG mot CSDL nen so lieu luon khop.
 * ======================================================================== */

'use strict';

const TABS = [
  ['overview',  '📊 Tổng Quan'],
  ['accounts',  '👥 Tài Khoản'],
  ['create',    '➕ Tạo Tài Khoản'],
  ['history',   '🧾 Lịch Sử · Doanh Thu'],
  ['plans',     '💳 Bảng Giá'],
  ['branding',  '📢 Giới Thiệu · Liên Hệ'],
  ['security',  '🛡️ Bảo Mật · Thiết Bị'],
];

const ACC_COLS = ['ID','Tài khoản','Họ tên','Vai trò','Gói cước','Kích hoạt','Hết hạn',
                  'Còn lại','Trạng thái','Máy','Đã trả','Lượt ĐN','Đăng nhập cuối',
                  'Điện thoại','Mã bản quyền'];

let ST = { accounts: [], plans: [], history: [], devices: [],
           revenue: null, branding: {}, sel: null, me: null };

/* ── Tiện ích ───────────────────────────────────────────────────────────── */

const $ = id => document.getElementById(id);

function money(n) {
  n = Number(n || 0);
  return n ? n.toLocaleString('vi-VN') + 'đ' : '0đ';
}

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function shortDate(s) {
  if (!s) return '—';
  const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : String(s).slice(0, 16);
}

function duration(d) {
  d = Number(d || 0);
  if (d >= 3650) return 'Vĩnh viễn';
  if (d >= 365) return Math.floor(d / 365) + ' năm';
  return d + ' ngày';
}

function toast(msg, kind = 'ok') {
  const el = document.createElement('div');
  el.className = 'toast t-' + kind;
  el.textContent = msg;
  $('toast').appendChild(el);
  setTimeout(() => el.remove(), kind === 'err' ? 7000 : 3800);
}

/* ── Gọi API ────────────────────────────────────────────────────────────── */

async function api(path, opt = {}) {
  const token = localStorage.getItem('ngan_token');
  const res = await fetch(path, {
    ...opt,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: 'Bearer ' + token } : {}),
      ...(opt.headers || {}),
    },
  });
  if (res.status === 401) { logout(); throw new Error('Phiên đăng nhập đã hết hạn.'); }
  const txt = await res.text();
  let data = {};
  try { data = txt ? JSON.parse(txt) : {}; } catch (_) { data = { detail: txt }; }
  if (!res.ok) throw new Error(data.detail || ('Lỗi ' + res.status));
  return data;
}

/* ── Đăng nhập ──────────────────────────────────────────────────────────── */

async function doLogin() {
  const u = $('g-user').value.trim(), p = $('g-pass').value;
  $('g-err').textContent = '';
  if (!u || !p) { $('g-err').textContent = 'Nhập đủ tài khoản và mật khẩu.'; return; }
  try {
    const r = await api('/api/auth/login', {
      method: 'POST', body: JSON.stringify({ username: u, password: p }),
    });
    if (!r.user || !r.user.is_admin) {
      $('g-err').textContent = 'Tài khoản này không có quyền quản trị.';
      return;
    }
    localStorage.setItem('ngan_token', r.token);
    localStorage.setItem('ngan_user', JSON.stringify(r.user));
    ST.me = r.user;
    boot();
  } catch (e) { $('g-err').textContent = e.message; }
}

function logout() {
  localStorage.removeItem('ngan_token');
  localStorage.removeItem('ngan_user');
  $('app').style.display = 'none';
  $('gate').style.display = 'block';
}

/* ── Khởi động ──────────────────────────────────────────────────────────── */

function buildTabs() {
  $('tabbar').innerHTML = TABS.map(([k, label], i) =>
    `<button class="tab${i === 0 ? ' active' : ''}" data-k="${k}" onclick="showTab('${k}')">${label}</button>`
  ).join('');
}

function showTab(k) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.k === k));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === 'p-' + k));
}

async function boot() {
  $('gate').style.display = 'none';
  $('app').style.display = 'block';
  const me = ST.me || JSON.parse(localStorage.getItem('ngan_user') || '{}');
  ST.me = me;
  $('who').textContent = '👤 ' + (me.display_name || me.username || '');
  buildTabs();
  showTab('overview');
  await loadAll();
}

async function loadAll() {
  try {
    const [acc, rev, pl, hist, dev, br] = await Promise.all([
      api('/api/admin/accounts'), api('/api/admin/revenue'),
      api('/api/admin/plans'), api('/api/admin/history?limit=1000'),
      api('/api/admin/devices'), api('/api/branding'),
    ]);
    ST.accounts = acc.accounts || [];
    ST.revenue  = rev;
    ST.plans    = pl.plans || [];
    ST.history  = hist.history || [];
    ST.devices  = dev.devices || [];
    ST.branding = br.branding || {};

    renderOverview(); renderAccounts(); renderHistory();
    renderPlans(); renderBranding(); renderDevices();
    fillPlanSelects();
  } catch (e) { toast(e.message, 'err'); }
}

/* ── 1. TỔNG QUAN ───────────────────────────────────────────────────────── */

function renderOverview() {
  // Ten truong lay dung theo license_manager.revenue_summary()
  const s = (ST.revenue && ST.revenue.summary) || {};
  const cards = [
    ['💰', 'Doanh thu hôm nay', money(s.today_revenue), '', '#22c55e'],
    ['📅', 'Doanh thu tháng này', money(s.month_revenue),
      `Trung bình ${money(s.avg_revenue)}/khách`, '#f59e0b'],
    ['🏆', 'Tổng doanh thu', money(s.total_revenue),
      `${s.orders || 0} giao dịch`, '#a855f7'],
    ['👥', 'Tài khoản', String(s.total_users ?? ST.accounts.length),
      `${s.active_users ?? 0} còn hạn · ${s.expired_users ?? 0} hết hạn · ` +
      `${s.expiring_soon ?? 0} sắp hết`, '#0ea5e9'],
  ];
  $('stats').innerHTML = cards.map(([i, l, v, sub, c]) =>
    `<div class="stat" style="border-left:3px solid ${c}">
       <div class="ico">${i}</div><div class="lbl">${l}</div>
       <div class="val" style="color:${c}">${v}</div>
       <div class="sub">${sub || ''}</div></div>`).join('');

  const bm = (ST.revenue && ST.revenue.by_month) || [];
  const max = Math.max(1, ...bm.map(x => Number(x.amount || 0)));
  $('chart').innerHTML = bm.length
    ? bm.map(x => {
        const a = Number(x.amount || 0);
        const h = Math.max(3, Math.round(a / max * 140));
        return `<div class="bar" style="height:${h}px" title="${esc(x.month)}: ${money(a)}">
                  ${a ? `<b>${(a / 1e6).toFixed(1)}tr</b>` : ''}
                  <span>${esc(String(x.month || '').slice(5))}</span></div>`;
      }).join('')
    : '<div class="hint">Chưa có dữ liệu doanh thu.</div>';

  const bp = (ST.revenue && ST.revenue.by_plan) || [];
  $('byplan').innerHTML = bp.length ? `<table><tbody>${bp.map(p =>
    `<tr><td>${esc(p.icon || '💳')} ${esc(p.name || p.plan)}</td>
         <td style="text-align:right">${p.count || 0} lượt</td>
         <td style="text-align:right;color:#4ade80">${money(p.amount)}</td></tr>`).join('')}</tbody></table>`
    : '<div class="hint">Chưa có giao dịch nào.</div>';

  const ex = (ST.revenue && ST.revenue.expiring) || [];
  $('expiring').innerHTML = ex.length ? `<table><tbody>${ex.map(u =>
    `<tr><td>${esc(u.username)}</td><td>${esc(u.display_name || '')}</td>
         <td>${esc(u.phone || '—')}</td>
         <td style="text-align:right"><span class="badge b-warn">còn ${u.days_left} ngày</span></td></tr>`
    ).join('')}</tbody></table>`
    : '<div class="hint">Không có khách nào sắp hết hạn. 👍</div>';
}

/* ── 2. TÀI KHOẢN ───────────────────────────────────────────────────────── */

function renderAccounts() {
  $('acc-head').innerHTML = ACC_COLS.map(c => `<th>${c}</th>`).join('');
  const q = ($('q').value || '').toLowerCase().trim();
  const f = $('f-status').value;

  const rows = ST.accounts.filter(u => {
    if (q && !(`${u.username} ${u.display_name || ''} ${u.phone || ''}`.toLowerCase().includes(q)))
      return false;
    if (f === 'valid'   && !u.is_valid) return false;
    if (f === 'expired' && !u.is_expired) return false;
    if (f === 'off'     && u.is_active) return false;
    return true;
  });

  $('acc-body').innerHTML = rows.map(u => {
    const st = !u.is_active ? '<span class="badge b-err">Đang khoá</span>'
      : u.is_expired ? '<span class="badge b-err">Hết hạn</span>'
      : (u.days_left <= 7 ? `<span class="badge b-warn">Còn ${u.days_left} ngày</span>`
                          : '<span class="badge b-ok">Còn hạn</span>');
    const role = u.is_admin ? '<span class="badge b-info">Quản trị</span>' : 'Người dùng';
    return `<tr data-u="${esc(u.username)}" onclick="selectAcc('${esc(u.username)}')"
              class="${ST.sel === u.username ? 'sel' : ''}">
      <td>${u.id}</td><td><b>${esc(u.username)}</b></td><td>${esc(u.display_name || '')}</td>
      <td>${role}</td><td>${esc(u.plan_name || u.plan || '')}</td>
      <td>${shortDate(u.activated_at)}</td><td>${shortDate(u.expires_at)}</td>
      <td>${u.days_left ?? 0}</td><td>${st}</td><td>${u.max_devices ?? 1}</td>
      <td>${money(u.total_paid)}</td><td>${u.login_count || 0}</td>
      <td>${shortDate(u.last_login)}</td><td>${esc(u.phone || '')}</td>
      <td class="mono" style="font-size:11px">${esc(u.license_key || '')}</td></tr>`;
  }).join('');

  $('acc-count').textContent = `Hiển thị ${rows.length} / ${ST.accounts.length} tài khoản.`;
  if (ST.sel) selectAcc(ST.sel, true);
}

function selectAcc(username, keep) {
  ST.sel = username;
  const u = ST.accounts.find(x => x.username === username);
  document.querySelectorAll('#acc-body tr').forEach(tr =>
    tr.classList.toggle('sel', tr.dataset.u === username));
  if (!u) { $('sel-actions').style.display = 'none'; return; }

  $('sel-info').innerHTML =
    `<b style="color:#f0abfc;font-size:15px">${esc(u.username)}</b><br>
     ${esc(u.display_name || '')}<br>
     Gói: ${esc(u.plan_name || u.plan)}<br>
     Hết hạn: ${shortDate(u.expires_at)} (còn ${u.days_left ?? 0} ngày)<br>
     Đã trả: ${money(u.total_paid)} · ${u.max_devices ?? 1} máy`;
  $('sel-actions').style.display = 'block';
  $('max-dev').value = u.max_devices ?? 1;

  if (!keep) {
    $('ext-btns').innerHTML = ST.plans.filter(p => p.enabled !== false).map(p =>
      `<button class="sm" onclick="extendPlan('${esc(p.code)}')">${esc(p.icon || '💳')} ${esc(p.name)}</button>`
    ).join('');
  }
}

function needSel() {
  if (!ST.sel) { toast('Hãy chọn một tài khoản trước.', 'err'); return null; }
  return ST.sel;
}

async function act(fn, okMsg) {
  try { const r = await fn(); toast(okMsg || r.message || 'Xong.'); await loadAll(); }
  catch (e) { toast(e.message, 'err'); }
}

const extendPlan = code => { const u = needSel(); if (u) act(() =>
  api('/api/admin/accounts/extend', { method: 'POST', body: JSON.stringify({ username: u, plan: code }) })); };

const extendDays = () => { const u = needSel(); if (u) act(() =>
  api('/api/admin/accounts/extend', { method: 'POST',
    body: JSON.stringify({ username: u, days: Number($('ext-days').value || 0) }) })); };

const setPass = () => {
  const u = needSel(); if (!u) return;
  const p = $('new-pass').value.trim();
  if (p.length < 4) { toast('Mật khẩu phải từ 4 ký tự.', 'err'); return; }
  act(() => api('/api/admin/accounts/password', { method: 'POST',
    body: JSON.stringify({ username: u, password: p }) }), `Đã đổi mật khẩu cho ${u}.`);
  $('new-pass').value = '';
};

const setDevices = () => { const u = needSel(); if (u) act(() =>
  api('/api/admin/accounts/devices', { method: 'POST',
    body: JSON.stringify({ username: u, max_devices: Number($('max-dev').value || 1) }) })); };

const setRole = role => { const u = needSel(); if (u) act(() =>
  api('/api/admin/accounts/role', { method: 'POST',
    body: JSON.stringify({ username: u, role }) })); };

const toggleAcc = active => { const u = needSel(); if (u) act(() =>
  api('/api/admin/accounts/toggle', { method: 'POST',
    body: JSON.stringify({ username: u, active }) })); };

function delAcc() {
  const u = needSel(); if (!u) return;
  if (!confirm(`Xoá vĩnh viễn tài khoản "${u}"?\n\nKhông thể hoàn tác.`)) return;
  act(() => api('/api/admin/accounts/' + encodeURIComponent(u), { method: 'DELETE' }));
  ST.sel = null;
}

function randPass(n = 10) {
  const s = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  return Array.from({ length: n }, () => s[Math.floor(Math.random() * s.length)]).join('');
}
const genPass  = () => $('new-pass').value = randPass();
const genPass2 = () => $('c-pass').value  = randPass();

/* ── 3. TẠO TÀI KHOẢN ───────────────────────────────────────────────────── */

function fillPlanSelects() {
  const opts = ST.plans.filter(p => p.enabled !== false).map(p =>
    `<option value="${esc(p.code)}">${esc(p.icon || '')} ${esc(p.name)} — ${duration(p.days)} · ${money(p.price)}</option>`
  ).join('');
  ['c-plan', 'a-plan'].forEach(id => { if ($(id)) $(id).innerHTML = opts; });
}

async function createAcc() {
  const u = $('c-user').value.trim(), p = $('c-pass').value.trim();
  if (!u || !p) { toast('Nhập tên đăng nhập và mật khẩu.', 'err'); return; }
  try {
    const r = await api('/api/admin/accounts', {
      method: 'POST',
      body: JSON.stringify({
        username: u, password: p, display_name: $('c-name').value.trim(),
        plan: $('c-plan').value, note: $('c-note').value.trim(),
      }),
    });
    const dev = Number($('c-dev').value || 1);
    if (dev > 1) {
      await api('/api/admin/accounts/devices', { method: 'POST',
        body: JSON.stringify({ username: u, max_devices: dev }) });
    }
    toast(r.message || 'Đã tạo tài khoản.');
    $('handover').value = handoverText(u, p, $('c-plan').value, r.expires_at, r.license_key);
    ['c-user', 'c-pass', 'c-name', 'c-note'].forEach(i => $(i).value = '');
    await loadAll();
  } catch (e) { toast(e.message, 'err'); }
}

function handoverText(user, pass, planCode, expires, key) {
  const b = ST.branding || {};
  const p = ST.plans.find(x => x.code === planCode) || {};
  return `PHIẾU BÀN GIAO TÀI KHOẢN — ${b.app_name || 'NGÂN STUDIO'}
${'='.repeat(52)}

  Tên đăng nhập : ${user}
  Mật khẩu      : ${pass}
  Gói cước      : ${p.name || planCode} (${duration(p.days)})
  Giá           : ${money(p.price)}
  Hết hạn       : ${expires || '—'}
  Mã bản quyền  : ${key || '—'}

HƯỚNG DẪN SỬ DỤNG
  1. Mở phần mềm, nhập tên đăng nhập và mật khẩu ở trên.
  2. Nếu máy chưa kích hoạt, phần mềm sẽ hiện MÃ MÁY.
     Gửi mã máy đó cho người bán để nhận mã kích hoạt.
  3. Dán mã kích hoạt vào ô "MÃ KÍCH HOẠT" rồi bấm Kích hoạt.

LƯU Ý
  · Mỗi tài khoản chỉ dùng trên số máy đã đăng ký.
  · Đổi máy vui lòng báo trước để được gỡ máy cũ.

HỖ TRỢ
  ${b.dev_name || ''}
  Zalo / ĐT : ${b.dev_phone || ''}
  Email     : ${b.dev_email || ''}
${'='.repeat(52)}`;
}

function copyHandover() {
  const t = $('handover').value;
  if (!t) { toast('Chưa có phiếu bàn giao.', 'err'); return; }
  navigator.clipboard.writeText(t).then(() => toast('Đã sao chép phiếu bàn giao.'));
}

/* ── 4. LỊCH SỬ ─────────────────────────────────────────────────────────── */

function renderHistory() {
  const q = ($('h-q').value || '').toLowerCase().trim();
  const rows = ST.history.filter(h => !q || String(h.username || '').toLowerCase().includes(q));
  $('h-body').innerHTML = rows.map(h =>
    `<tr><td>${esc(h.created_at || '')}</td><td><b>${esc(h.username || '')}</b></td>
     <td>${esc(h.action || '')}</td><td>${esc(h.plan || '')}</td>
     <td>${h.days || 0}</td><td style="color:#4ade80">${money(h.amount)}</td>
     <td>${shortDate(h.new_expires)}</td><td>${esc(h.operator || '')}</td>
     <td>${esc(h.note || '')}</td></tr>`).join('');
  const sum = rows.reduce((a, h) => a + Number(h.amount || 0), 0);
  $('h-sum').textContent = `${rows.length} giao dịch · Tổng: ${money(sum)}`;
}

/* ── 5. BẢNG GIÁ ────────────────────────────────────────────────────────── */

function renderPlans() {
  $('plan-body').innerHTML = ST.plans.map(p => `
    <tr>
      <td class="mono">${esc(p.code)}</td>
      <td><input value="${esc(p.name)}" id="pl-name-${esc(p.code)}" style="min-width:180px"></td>
      <td><input type="number" value="${p.days}" id="pl-days-${esc(p.code)}" style="width:100px"></td>
      <td><input type="number" value="${p.price}" id="pl-price-${esc(p.code)}" style="width:130px"></td>
      <td><input value="${esc(p.icon || '')}" id="pl-icon-${esc(p.code)}" style="width:60px"></td>
      <td style="text-align:center"><input type="checkbox" id="pl-en-${esc(p.code)}"
          ${p.enabled !== false ? 'checked' : ''} style="width:auto"></td>
      <td><input type="number" value="${p.order || 0}" id="pl-ord-${esc(p.code)}" style="width:70px"></td>
      <td><button class="sm accent" onclick="savePlan('${esc(p.code)}')">Lưu</button>
          <button class="sm danger" onclick="delPlan('${esc(p.code)}')">🗑</button></td>
    </tr>`).join('');
}

const savePlan = code => act(() => api('/api/admin/plans', {
  method: 'POST',
  body: JSON.stringify({
    code,
    name:  $(`pl-name-${code}`).value,
    days:  Number($(`pl-days-${code}`).value || 30),
    price: Number($(`pl-price-${code}`).value || 0),
    icon:  $(`pl-icon-${code}`).value,
    enabled: $(`pl-en-${code}`).checked,
    order: Number($(`pl-ord-${code}`).value || 0),
    desc: (ST.plans.find(p => p.code === code) || {}).desc || '',
  }),
}));

function delPlan(code) {
  if (!confirm(`Xoá gói "${code}"?`)) return;
  act(() => api('/api/admin/plans/' + encodeURIComponent(code), { method: 'DELETE' }));
}

function addPlan() {
  const code = prompt('Mã gói mới (không dấu, không cách — vd: month6):');
  if (!code) return;
  act(() => api('/api/admin/plans', { method: 'POST',
    body: JSON.stringify({ code: code.trim(), name: 'Gói mới', days: 30, price: 0,
                           icon: '💳', enabled: true, order: 99 }) }));
}

function resetPlans() {
  if (!confirm('Khôi phục 5 gói mặc định?\nCác gói tự thêm sẽ giữ nguyên.')) return;
  act(() => api('/api/admin/plans/reset', { method: 'POST' }));
}

/* ── 6. GIỚI THIỆU ──────────────────────────────────────────────────────── */

const B_FIELDS = ['app_name','app_slogan','dev_name','dev_email','dev_phone','dev_zalo',
                  'intro_title','intro_short','buy_guide','bank_info','support_note'];

function renderBranding() {
  const b = ST.branding || {};
  B_FIELDS.forEach(f => { if ($('b-' + f)) $('b-' + f).value = b[f] || ''; });
  $('b-features').value = (b.features || []).join('\n');
  refreshPreview();
}

function refreshPreview() {
  fetch('/api/branding').then(r => r.json())
    .then(d => { $('b-preview').value = d.text || ''; })
    .catch(() => {});
}

async function saveBranding() {
  const data = {};
  B_FIELDS.forEach(f => { if ($('b-' + f)) data[f] = $('b-' + f).value; });
  data.features = $('b-features').value.split('\n').map(s => s.trim()).filter(Boolean);
  try {
    const r = await api('/api/admin/branding', { method: 'POST', body: JSON.stringify(data) });
    ST.branding = r.branding || data;
    toast(r.message || 'Đã lưu nội dung giới thiệu.');
    refreshPreview();
  } catch (e) { toast(e.message, 'err'); }
}

async function resetBranding() {
  if (!confirm('Khôi phục toàn bộ nội dung giới thiệu về mặc định?')) return;
  try {
    const r = await api('/api/admin/branding/reset', { method: 'POST' });
    ST.branding = r.branding || {};
    renderBranding();
    toast(r.message || 'Đã khôi phục mặc định.');
  } catch (e) { toast(e.message, 'err'); }
}

/* ── 7. BẢO MẬT · THIẾT BỊ ──────────────────────────────────────────────── */

async function genActivation() {
  const u = $('a-user').value.trim(), h = $('a-hwid').value.trim();
  if (!u || !h) { toast('Nhập tài khoản và mã máy của khách.', 'err'); return; }
  const days = Number($('a-days').value || 0);
  try {
    const r = await api('/api/admin/activation', {
      method: 'POST',
      body: JSON.stringify({ username: u, hwid: h,
                             plan: days ? null : $('a-plan').value,
                             days: days || null }),
    });
    $('a-code').value = r.code;
    toast(`Đã sinh mã ${r.days} ngày cho "${u}".`);
  } catch (e) { toast(e.message, 'err'); }
}

function copyCode() {
  const c = $('a-code').value;
  if (!c) { toast('Chưa sinh mã.', 'err'); return; }
  navigator.clipboard.writeText(c).then(() => toast('Đã sao chép mã kích hoạt.'));
}

function renderDevices() {
  const q = ($('d-q').value || '').toLowerCase().trim();
  const rows = ST.devices.filter(d => !q || String(d.username || '').toLowerCase().includes(q));
  $('d-body').innerHTML = rows.map(d => `
    <tr><td>${d.id}</td><td><b>${esc(d.username)}</b></td><td>${esc(d.machine || '')}</td>
      <td class="mono" style="font-size:11px">${esc(d.hwid || '')}</td>
      <td>${shortDate(d.first_seen)}</td><td>${shortDate(d.last_seen)}</td>
      <td>${d.login_count || 0}</td>
      <td>${d.blocked ? '<span class="badge b-err">Đã chặn</span>'
                      : '<span class="badge b-ok">Hoạt động</span>'}</td>
      <td>
        <button class="sm" onclick="blockDev(${d.id},${d.blocked ? 'false' : 'true'})">
          ${d.blocked ? 'Bỏ chặn' : 'Chặn'}</button>
        <button class="sm danger" onclick="delDev(${d.id})">🗑</button>
      </td></tr>`).join('')
    || '<tr><td colspan="9" class="hint">Chưa có thiết bị nào được kích hoạt.</td></tr>';
}

const blockDev = (id, blocked) => act(() =>
  api(`/api/admin/devices/${id}/block`, { method: 'POST', body: JSON.stringify({ blocked }) }));

function delDev(id) {
  if (!confirm('Gỡ thiết bị này? Khách sẽ phải kích hoạt lại.')) return;
  act(() => api('/api/admin/devices/' + id, { method: 'DELETE' }));
}

/* ── Xuất CSV ───────────────────────────────────────────────────────────── */

async function exportCsv(kind) {
  const token = localStorage.getItem('ngan_token');
  try {
    const res = await fetch(`/api/admin/export/${kind}.csv`,
                            { headers: { Authorization: 'Bearer ' + token } });
    if (!res.ok) throw new Error('Không xuất được tệp.');
    const blob = await res.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `ngan_${kind}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
    toast('Đã tải tệp CSV.');
  } catch (e) { toast(e.message, 'err'); }
}

/* ── Khởi chạy ──────────────────────────────────────────────────────────── */

window.addEventListener('DOMContentLoaded', () => {
  $('g-pass').addEventListener('keydown', e => { if (e.key === 'Enter') doLogin(); });
  $('g-user').addEventListener('keydown', e => { if (e.key === 'Enter') $('g-pass').focus(); });

  const tok = localStorage.getItem('ngan_token');
  const me  = JSON.parse(localStorage.getItem('ngan_user') || 'null');
  if (tok && me && me.is_admin) { ST.me = me; boot(); }
});
