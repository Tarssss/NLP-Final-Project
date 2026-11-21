// 前端逻辑：调用 /api 接口，渲染可用性、提交预订、取消预订。
const $ = (id) => document.getElementById(id);

function todayISO() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function setMsg(el, text, ok) {
  el.textContent = text;
  el.className = "msg " + (ok ? "ok" : "err");
}

async function api(path, options) {
  const res = await fetch(path, options);
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) {
    const msg = (data && data.error) ? data.error : `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

async function loadRooms() {
  const data = await api("/api/rooms");
  const sel = $("roomSelect");
  sel.innerHTML = "";
  data.rooms.forEach((r) => {
    const o = document.createElement("option");
    o.value = r.id;
    o.textContent = `${r.name}（${r.capacity} 人 · ${r.location || ""}）`;
    sel.appendChild(o);
  });
}

async function loadAvailability() {
  const date = $("date").value || todayISO();
  try {
    const data = await api(`/api/availability?date=${encodeURIComponent(date)}`);
    const box = $("availability");
    box.innerHTML = "";
    data.rooms.forEach((room) => {
      const card = document.createElement("div");
      card.className = "room-card";
      const h = document.createElement("h3");
      // BUG-02：用 textContent 构建，避免任何用户/服务端可控字段被当作 HTML 解析
      h.textContent = room.name + " ";
      const meta = document.createElement("span");
      meta.className = "meta";
      meta.textContent = `${room.capacity} 人 · ${room.location || ""}`;
      h.appendChild(meta);
      card.appendChild(h);
      const slots = document.createElement("div");
      slots.className = "slots";
      room.slots.forEach((s) => {
        const el = document.createElement("span");
        el.className = "slot" + (s.status === "booked" ? " booked" : "");
        el.textContent = `${s.start}-${s.end}` + (s.booker ? ` ${s.booker}` : "");
        el.title = s.status === "booked" ? `已预订：${s.booker}` : "空闲";
        slots.appendChild(el);
      });
      card.appendChild(slots);
      box.appendChild(card);
    });
    setMsg($("availMsg"), `已加载 ${data.date} 的可用性（${data.rooms.length} 间房）`, true);
  } catch (e) {
    setMsg($("availMsg"), "查询失败：" + e.message, false);
  }
}

async function submitBooking(ev) {
  ev.preventDefault();
  const payload = {
    room_id: parseInt($("roomSelect").value, 10),
    date: $("bDate").value || todayISO(),
    start: $("bStart").value,
    end: $("bEnd").value,
    booker: $("bBooker").value.trim(),
  };
  try {
    const created = await api("/api/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setMsg($("bookMsg"), `预订成功：#${created.id} ${created.date} ${created.start}-${created.end}`, true);
    await loadAvailability();
    await loadBookings();
  } catch (e) {
    setMsg($("bookMsg"), "预订失败：" + e.message, false);
  }
}

async function loadBookings() {
  const booker = $("filterBooker").value.trim();
  const q = booker ? `?booker=${encodeURIComponent(booker)}` : "";
  try {
    const data = await api("/api/bookings" + q);
    const tbody = $("bookingsTable").querySelector("tbody");
    tbody.innerHTML = "";
    if (data.bookings.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 7;
      td.textContent = "暂无预订";
      tr.appendChild(td);
      tbody.appendChild(tr);
    }
    data.bookings.forEach((b) => {
      const tr = document.createElement("tr");
      if (b.status === "cancelled") tr.className = "cancelled";
      // BUG-02：逐单元格用 textContent 写入，booker 等字段不再经 innerHTML 解析
      [b.id, b.room_id, b.date, `${b.start}-${b.end}`, b.booker, b.status].forEach((v) => {
        const td = document.createElement("td");
        td.textContent = String(v);
        tr.appendChild(td);
      });
      const td = document.createElement("td");
      if (b.status === "active") {
        const btn = document.createElement("button");
        btn.className = "danger";
        btn.textContent = "取消";
        btn.onclick = () => askCancel(b.id);
        td.appendChild(btn);
      } else {
        td.textContent = "—";
      }
      tr.appendChild(td);
      tbody.appendChild(tr);
    });
    setMsg($("listMsg"), `共 ${data.bookings.length} 条预订`, true);
  } catch (e) {
    setMsg($("listMsg"), "加载失败：" + e.message, false);
  }
}

// 内联取消确认（替代 window.confirm，便于页面内可见与截图存证）
function askCancel(id) {
  const box = $("confirmBox");
  box.style.display = "block";
  box.innerHTML = "";
  const text = document.createElement("span");
  text.textContent = `确认取消预订 #${id} 吗？此操作不可撤销。`;
  const yes = document.createElement("button");
  yes.className = "danger";
  yes.textContent = "确认取消";
  yes.onclick = () => { box.style.display = "none"; cancelBooking(id); };
  const no = document.createElement("button");
  no.className = "ghost";
  no.textContent = "返回";
  no.onclick = () => { box.style.display = "none"; };
  box.appendChild(text);
  box.appendChild(yes);
  box.appendChild(no);
}

async function cancelBooking(id) {
  try {
    const res = await api(`/api/bookings/${id}`, { method: "DELETE" });
    setMsg($("listMsg"), `已取消预订 #${res.id}（状态：${res.status}）`, true);
    await loadAvailability();
    await loadBookings();
  } catch (e) {
    setMsg($("listMsg"), "取消失败：" + e.message, false);
  }
}

window.addEventListener("DOMContentLoaded", async () => {
  const t = todayISO();
  $("date").value = t;
  $("bDate").value = t;
  $("bookingForm").addEventListener("submit", submitBooking);
  $("loadBtn").addEventListener("click", loadAvailability);
  $("listBtn").addEventListener("click", loadBookings);
  try {
    await loadRooms();
    await loadAvailability();
    await loadBookings();
  } catch (e) {
    setMsg($("availMsg"), "初始化失败：" + e.message, false);
  }
});
