/* 仪表盘前端逻辑（原生 JS，无构建、无外部依赖）。
 * 数据来源：
 *   GET /api/dashboard?from=&to=&room_id=  → 全部聚合指标（规格 §4.3）
 *   GET /api/bookings                      → 时段明细，用于热力图（规格 §5 行=星期/列=时段）
 * 契约：百分比为数值（不带 %），时长双字段 _minutes/_hours，空集返回 0/空数组。
 *
 * 安全约定（MF-06）：所有用户/后端数据一律用 createElement + textContent 渲染，
 * 不再使用 innerHTML 拼接数据（与团队 BUG-02 修复约定一致）。
 */
'use strict';

var OPEN_MIN = 480, CLOSE_MIN = 1200, SLOT = 30;
var WEEKDAYS = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];

function $(id) { return document.getElementById(id); }
function f1(n) { return Number(n || 0).toFixed(1); }
function hhmm(m) { return ('0' + Math.floor(m / 60)).slice(-2) + ':' + ('0' + (m % 60)).slice(-2); }
/* MF-08：默认日期改用 UTC 计算，避免本地时区与后端 date.today() 跨日不一致。 */
function isoOffset(days) {
  var d = new Date();
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

/* ---------- 初始化 ---------- */
function init() {
  $('from').value = isoOffset(-29);
  $('to').value = isoOffset(0);
  $('queryBtn').addEventListener('click', query);
  loadRooms().then(query);
}

function loadRooms() {
  return fetch('/api/rooms').then(function (r) { return r.json(); }).then(function (d) {
    var sel = $('room');
    (d.rooms || []).forEach(function (rm) {
      var o = document.createElement('option');
      o.value = rm.id; o.textContent = rm.name;
      sel.appendChild(o);
    });
  }).catch(function () { /* 房间列表失败不阻断主查询 */ });
}

/* ---------- 主查询 ---------- */
function query() {
  var p = new URLSearchParams();
  if ($('from').value) p.set('from', $('from').value);
  if ($('to').value) p.set('to', $('to').value);
  if ($('room').value) p.set('room_id', $('room').value);
  $('status').textContent = '加载中…';

  return fetch('/api/dashboard?' + p.toString()).then(function (res) {
    return res.json().then(function (data) {
      if (!res.ok) { $('status').textContent = '错误：' + (data.error || res.status); return; }
      $('status').textContent = '区间 ' + data.range.from + ' ~ ' + data.range.to +
        '（' + data.range.days + ' 天）';
      render(data);
      return renderHeatmap($('from').value, $('to').value, $('room').value);
    });
  }).catch(function (e) { $('status').textContent = '请求失败：' + e.message; });
}

/* ---------- 渲染 ---------- */
function render(d) {
  var t = d.totals;
  $('c-total').textContent = t.total_bookings;
  $('c-hours').textContent = f1(t.total_duration_hours);
  $('c-cancel').textContent = t.cancelled_bookings;
  $('c-rate').textContent = f1(t.cancellation_rate);

  // 房间表格（MF-06：createElement + textContent）
  var tb = $('roomsTable').querySelector('tbody');
  tb.innerHTML = '';
  if (!d.rooms.length) {
    tb.appendChild(emptyRow(6, '区间内无房间数据'));
  }
  d.rooms.forEach(function (r) {
    var tr = document.createElement('tr');
    tr.appendChild(td(r.name));
    tr.appendChild(td(r.capacity));
    tr.appendChild(td(r.booking_count));
    tr.appendChild(td(f1(r.total_hours)));
    tr.appendChild(td(f1(r.utilization) + '%'));
    var lvlTd = document.createElement('td');
    var span = document.createElement('span');
    span.className = 'lvl ' + r.usage_level;
    span.textContent = lvlName(r.usage_level);
    lvlTd.appendChild(span);
    tr.appendChild(lvlTd);
    tb.appendChild(tr);
  });

  // 最繁忙（MF-05：删除孤立死代码 $('busiestlot');）
  $('busy-date').textContent = d.busiest_date
    ? d.busiest_date.date + '（' + d.busiest_date.booking_count + ' 次）' : '无数据';
  $('busy-slot').textContent = d.busiest_slot
    ? d.busiest_slot.weekday_name + ' ' + d.busiest_slot.start + '-' + d.busiest_slot.end +
      '（' + d.busiest_slot.count + ' 次）' : '无数据';
  // MF-02：展示全局最繁忙时段（不分星期）
  if ($('busy-slot-global')) {
    $('busy-slot-global').textContent = d.busiest_slot_global
      ? d.busiest_slot_global.start + '-' + d.busiest_slot_global.end +
        '（' + d.busiest_slot_global.count + ' 次）' : '无数据';
  }

  drawBar(d.rooms);
  drawPie(t.cancellation_rate);

  // 高/低使用
  fillList('high-list', d.high_usage_rooms, '无高使用房间');
  fillList('low-list', d.low_usage_rooms, '无低使用房间');

  // 建议（MF-06：createElement + textContent）
  var ul = $('recs'); ul.innerHTML = '';
  if (!d.recommendations.length) {
    ul.appendChild(emptyLi('无建议'));
  }
  d.recommendations.forEach(function (r) {
    var li = document.createElement('li');
    li.appendChild(document.createTextNode(r.text));
    var code = document.createElement('span');
    code.className = 'code';
    code.textContent = '[' + r.code + ']';
    li.appendChild(code);
    ul.appendChild(li);
  });
  $('notes').textContent = (d.notes && d.notes.length) ? '注：' + d.notes.join('；') : '';
}

function lvlName(l) { return l === 'high' ? '高' : (l === 'low' ? '低' : '正常'); }
function td(text) { var c = document.createElement('td'); c.textContent = text; return c; }
function emptyRow(cols, text) {
  var tr = document.createElement('tr');
  var c = document.createElement('td');
  c.colSpan = cols; c.className = 'empty'; c.textContent = text;
  tr.appendChild(c); return tr;
}
function emptyLi(text) { var li = document.createElement('li'); li.className = 'empty'; li.textContent = text; return li; }
function fillList(id, arr, emptyText) {
  var ul = $(id); ul.innerHTML = '';
  if (!arr.length) { ul.appendChild(emptyLi(emptyText)); return; }
  arr.forEach(function (r) {
    var li = document.createElement('li');
    var b = document.createElement('b');
    b.textContent = r.name;
    li.appendChild(b);
    li.appendChild(document.createTextNode(' — 利用率 ' + f1(r.utilization) + '%'));
    ul.appendChild(li);
  });
}

/* ---------- 柱状图（canvas，无外部库） ---------- */
function drawBar(rooms) {
  var cv = $('bar');
  var dpr = window.devicePixelRatio || 1;
  var w = cv.clientWidth || 600, h = 220;
  cv.width = w * dpr; cv.height = h * dpr;
  var ctx = cv.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  var pad = { l: 40, r: 12, t: 12, b: 34 };
  var plotW = w - pad.l - pad.r, plotH = h - pad.t - pad.b;
  var max = Math.max(1, Math.max.apply(null, rooms.map(function (r) { return r.booking_count; })));

  // 轴
  ctx.strokeStyle = '#e5e7eb'; ctx.fillStyle = '#6b7280'; ctx.font = '11px sans-serif';
  for (var i = 0; i <= 4; i++) {
    var y = pad.t + plotH - (plotH * i / 4);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(pad.l + plotW, y); ctx.stroke();
    ctx.fillText(String(Math.round(max * i / 4)), 6, y + 4);
  }
  if (!rooms.length) {
    ctx.fillText('区间内无数据', pad.l + 8, pad.t + 20); return;
  }
  var bw = plotW / rooms.length;
  rooms.forEach(function (r, idx) {
    var bh = plotH * (r.booking_count / max);
    var x = pad.l + idx * bw + bw * 0.18;
    var y = pad.t + plotH - bh;
    ctx.fillStyle = r.usage_level === 'high' ? '#dc2626' : (r.usage_level === 'low' ? '#059669' : '#2563eb');
    ctx.fillRect(x, y, bw * 0.64, bh);
    ctx.fillStyle = '#1f2937'; ctx.font = '11px sans-serif';
    ctx.fillText(String(r.booking_count), x + bw * 0.2, y - 3);
    ctx.fillStyle = '#6b7280';
    ctx.save();
    ctx.translate(pad.l + idx * bw + bw / 2, h - 8);
    ctx.textAlign = 'center';
    ctx.fillText(r.name.replace('会议室 ', ''), 0, 0);
    ctx.restore();
  });
}

/* ---------- 饼图（取消率） ---------- */
function drawPie(rate) {
  var cv = $('pie'), ctx = cv.getContext('2d');
  var cx = 100, cy = 100, R = 80;
  ctx.clearRect(0, 0, 200, 200);
  var frac = Math.max(0, Math.min(100, rate)) / 100;
  // 底：有效预订
  ctx.beginPath(); ctx.moveTo(cx, cy);
  ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.closePath();
  ctx.fillStyle = '#2563eb'; ctx.fill();
  // 取消扇区
  if (frac > 0) {
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, R, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * frac); ctx.closePath();
    ctx.fillStyle = '#dc2626'; ctx.fill();
  }
  // 中心白圈
  ctx.beginPath(); ctx.arc(cx, cy, R * 0.55, 0, Math.PI * 2);
  ctx.fillStyle = '#fff'; ctx.fill();
  ctx.fillStyle = '#1f2937'; ctx.font = 'bold 20px sans-serif'; ctx.textAlign = 'center';
  ctx.fillText(f1(rate) + '%', cx, cy + 7);
  ctx.textAlign = 'left';
  $('pie-label').textContent = '取消率 ' + f1(rate) + '%（红=取消，蓝=有效）';
}

/* ---------- 热力图（由 /api/bookings 明细按 §3.1 规则展开） ---------- */
function renderHeatmap(from, to, roomId) {
  return fetch('/api/bookings').then(function (r) { return r.json(); }).then(function (d) {
    var grid = [];
    for (var w = 0; w < 7; w++) { grid.push(new Array(24).fill(0)); }
    (d.bookings || []).forEach(function (b) {
      if (b.status !== 'active') return;
      if (from && b.date < from) return;
      if (to && b.date > to) return;
      if (roomId && String(b.room_id) !== String(roomId)) return;
      var wd = (new Date(b.date + 'T00:00:00').getDay() + 6) % 7; // 0=周一
      var s = toMin(b.start), e = toMin(b.end);
      for (var t = OPEN_MIN; t < CLOSE_MIN; t += SLOT) {
        if (t < e && t + SLOT > s) { grid[wd][t / SLOT - OPEN_MIN / SLOT] += 1; }
      }
    });
    var max = 0;
    grid.forEach(function (row) { row.forEach(function (v) { if (v > max) max = v; }); });

    var host = $('heatmap'); host.innerHTML = '';
    // 表头
    host.appendChild(cellDiv('', 'hlabel'));
    for (var t2 = OPEN_MIN; t2 < CLOSE_MIN; t2 += SLOT) {
      host.appendChild(cellDiv(t2 % 60 === 0 ? hhmm(t2) : '', 'hlabel'));
    }
    for (var w2 = 0; w2 < 7; w2++) {
      host.appendChild(cellDiv(WEEKDAYS[w2], 'rowlabel'));
      for (var c = 0; c < 24; c++) {
        var v = grid[w2][c];
        var lvl = max === 0 ? 0 : Math.min(4, Math.ceil(v / max * 4));
        var el = cellDiv('', 'cell s' + lvl);
        el.title = WEEKDAYS[w2] + ' ' + hhmm(OPEN_MIN + c * SLOT) + ' 预订 ' + v + ' 次';
        host.appendChild(el);
      }
    }
  }).catch(function () { $('heatmap').innerHTML = '<p class="empty">热力图数据加载失败</p>'; });
}
function cellDiv(text, cls) { var d = document.createElement('div'); d.className = cls; d.textContent = text; return d; }
function toMin(s) { var p = String(s).split(':'); return parseInt(p[0], 10) * 60 + parseInt(p[1], 10); }

document.addEventListener('DOMContentLoaded', init);
