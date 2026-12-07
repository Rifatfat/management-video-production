/* Prototype memakai data fiktif di memori. Muat ulang halaman untuk memulai kembali. */
const $ = (selector) => document.querySelector(selector);
const projects = Object.fromEntries(demoProjects.map(project => [project.id, {
  name: project.name, status: project.status, client: project.client,
  members: project.assignments.map(assignment => assignment.name),
  deadline: projectContext[project.id].deadline,
}]));
const zones = {
  'Asia/Jakarta': { label: 'WIB', offset: '+07:00' },
  'Asia/Makassar': { label: 'WITA', offset: '+08:00' },
  'Asia/Jayapura': { label: 'WIT', offset: '+09:00' },
};
let events = structuredClone(seedEvents);
const calendarQuery = new URLSearchParams(location.search);
let role = calendarQuery.get('role') === 'worker' ? 'worker' : 'admin';
let display = calendarQuery.get('mode') === 'agenda' || matchMedia('(max-width: 767px)').matches ? 'agenda' : 'month';
let month = 10;
let year = 2026;
let editingId = null;
let candidate = null;
let lastChange = null;
let toastTimer;
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
const dayKey = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
const dateLabel = (value, options = {}) => new Date(`${value}T12:00:00`).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric', ...options });
const zoneLabel = (event) => zones[event.zone].label;
function eventTime(event) {
  if (event.allDay) return 'Sepanjang hari';
  const hours = event.endTime ? `${event.time.replace(':', '.')}–${event.endTime.replace(':', '.')}` : event.time.replace(':', '.');
  return `${hours} ${zoneLabel(event)}`;
}
function when(event) {
  const dates = event.date === event.end ? dateLabel(event.date) : `${dateLabel(event.date)}–${dateLabel(event.end)}`;
  return `${dates} · ${eventTime(event)}`;
}
function toast(value) {
  clearTimeout(toastTimer);
  $('#toast').textContent = value;
  $('#toast').classList.add('visible');
  toastTimer = setTimeout(() => $('#toast').classList.remove('visible'), 4200);
}
function closeDialogs() { document.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close()); }
function openDialog(id) { closeDialogs(); $(`#${id}`).showModal(); }
function dialogHeading(title, id, subtitle = '') {
  return `<div class="dialog-heading"><div>${subtitle ? `<p class="eyebrow">${esc(subtitle)}</p>` : ''}<h2 id="${id}-title">${esc(title)}</h2></div><button class="square" data-close="${id}" aria-label="Tutup">×</button></div>`;
}
function visibleEvents() { return events.filter((event) => role === 'admin' || projects[event.project].members.includes('Budi')); }
function calendarItems() {
  const items = [...visibleEvents()];
  for (const [id, project] of Object.entries(projects)) {
    if (project.deadline && (role === 'admin' || project.members.includes('Budi'))) {
      items.push({ id: `deadline-${id}`, project: id, name: 'Deadline', date: project.deadline, end: project.deadline, allDay: true, deadline: true });
    }
  }
  return items.sort((a, b) => a.date.localeCompare(b.date) || (a.time || '').localeCompare(b.time || ''));
}
function itemsOn(date) { return calendarItems().filter((event) => event.date <= date && event.end >= date); }
function eventCard(event, { preview = false } = {}) {
  const project = projects[event.project];
  return agendaRow({
    date: event.date, end: event.end,
    title: event.deadline ? 'Deadline ' + project.name : event.name,
    project: event.deadline ? project.client : project.name,
    time: event.deadline ? '' : eventTime(event),
    location: event.location, crew: project.members,
    notes: preview ? event.notes : '',
    deadline: event.deadline, delayed: project.status === 'Ditunda', color: event.project,
  }, esc, { tag: 'button', attributes: `type="button" data-event="${esc(event.id)}"` });
}
function renderMonth() {
  const start = (new Date(year, month, 1).getDay() + 6) % 7;
  const days = new Date(year, month + 1, 0).getDate();
  const cells = Math.ceil((start + days) / 7) * 7;
  let html = '<div class="month-grid">' + ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'].map((day) => `<div class="weekday">${day}</div>`).join('');
  for (let index = 0; index < cells; index++) {
    const number = index - start + 1;
    if (number < 1 || number > days) { html += '<div class="day-cell empty" aria-hidden="true"></div>'; continue; }
    const date = dayKey(new Date(year, month, number));
    const items = itemsOn(date);
    const label = dateLabel(date, {weekday: 'long', month: 'long'});
    html += `<div class="day-cell" data-preview-cell><button class="date-button ${items.length ? 'has-event' : ''}" data-day="${date}" data-preview-date="${esc(label)}" aria-label="${dateLabel(date)}, ${items.length} penanda">${number}</button>`;
    for (const event of items) {
      html += `<button class="calendar-event ${event.project === 'b' ? 'blue' : ''} ${event.deadline ? 'deadline' : ''}" data-event="${event.id}">${event.deadline ? '◇ Deadline' : esc(projects[event.project].name)}<span>${esc(event.deadline ? projects[event.project].name : `${event.allDay ? 'Sehari' : event.time.replace(':', '.') + ' ' + zoneLabel(event)} · ${event.name}`)}</span>${event.project === 'b' ? '<span>Ditunda</span>' : ''}</button>`;
    }
    html += '<div class="dot-row" aria-hidden="true">' + items.map((event) => `<i class="event-dot ${event.project === 'b' ? 'blue' : ''} ${event.deadline ? 'deadline' : ''}"></i>`).join('') + '</div></div>';
  }
  $('#calendar').innerHTML = html + '</div>';
}
function renderAgenda() {
  const first = dayKey(new Date(year, month, 1));
  const last = dayKey(new Date(year, month + 1, 0));
  const items = calendarItems().filter((event) => event.date <= last && event.end >= first);
  $('#calendar').innerHTML = `<section aria-labelledby="agenda-title">
    <div class="agenda-heading"><h2 id="agenda-title">Jadwal & Deadline</h2>
      <p>${items.length} kegiatan dan deadline · ${esc($('#period').textContent)}</p></div>
    ${items.length ? '<div class="agenda-items">' + items.map(eventCard).join('') + '</div>' :
      '<div class="empty-state"><h3>Belum ada jadwal bulan ini</h3><p>Pilih bulan lain untuk melihat kegiatan dan deadline.</p></div>'}
  </section>`;
}
const closeDatePreview = bindDatePreview($('#calendar'), $('#date-preview'), (date, body) => {
  const items = itemsOn(date.dataset.day);
  body.innerHTML = items.length ? `<div class="agenda-items">${items.map(event => eventCard(event, { preview: true })).join('')}</div>` :
    '<p>Belum ada kegiatan atau deadline.</p>';
});
function render() {
  closeDatePreview?.();
  $('#period').textContent = new Date(year, month, 1).toLocaleDateString('id-ID', { month: 'long', year: 'numeric' });
  $('#today').hidden = year === 2026 && month === 10;
  $('#scope').textContent = role === 'admin' ? 'Semua project' : 'Jadwal saya · Budi';
  $('#add-event').hidden = role !== 'admin';
  $('#legend-b').hidden = role !== 'admin';
  $('#identity').innerHTML = role === 'admin' ? 'Admin<span>Pengelola project</span>' : 'Budi<span>Editor · Videografer</span>';
  $('.avatar').textContent = role === 'admin' ? 'AD' : 'BU';
  paintNavigation($('#desktop-nav'), role === 'admin' ? ['Beranda', 'Project', 'Kalender', 'Pekerja', 'Rekap'] : ['Beranda', 'Kalender', 'Riwayat'], 'Kalender');
  paintNavigation($('#mobile-nav'), role === 'admin' ? ['Beranda', 'Project', 'Kalender', 'Lainnya'] : ['Beranda', 'Kalender', 'Riwayat'], 'Kalender');
  $('#month-view').setAttribute('aria-pressed', display === 'month');
  $('#agenda-view').setAttribute('aria-pressed', display === 'agenda');
  $('.legend').hidden = display === 'agenda';
  if (display === 'month') renderMonth(); else renderAgenda();
}
function showDay(date) {
  const events = itemsOn(date);
  $('#day-content').innerHTML = dialogHeading(dateLabel(date), 'day', 'Kegiatan dan deadline') + `<div class="agenda-items">${events.length ? events.map(eventCard).join('') : '<p class="muted">Belum ada kegiatan atau deadline pada tanggal ini.</p>'}</div>`;
  openDialog('day');
}
function showDetails(id, saved = false) {
  const event = calendarItems().find((item) => item.id === id);
  if (!event) return;
  const project = projects[event.project];
  let html = dialogHeading(event.name, 'details', project.name).replace('id="details-title"', 'id="detail-title"');
  if (saved) html += '<p class="alert success">Perubahan jadwal tersimpan di prototype.</p>';
  if (project.status === 'Ditunda') html += '<span class="status-label">Project ditunda</span>';
  html += `<dl class="detail-block"><dt>${event.deadline ? 'Deadline project' : 'Waktu kegiatan'}</dt><dd>${esc(event.deadline ? dateLabel(event.date) : when(event))}</dd>`;
  if (!event.deadline) html += `<dt>Zona waktu</dt><dd>${esc(zoneLabel(event))} · ${esc(event.zone)}</dd><dt>Lokasi</dt><dd>${esc(event.location || 'Belum ditentukan')}</dd><dt>Pekerja project</dt><dd>${project.members.join(' · ')}</dd><dt>Keterangan</dt><dd>${esc(event.notes || 'Belum ada keterangan')}</dd>`;
  html += '</dl>';
  if (!event.deadline) html += '<p class="form-help">Semua pekerja project mengikuti kegiatan ini.</p>';
  html += `<footer class="dialog-footer"><button data-project="${event.project}">Lihat project</button>`;
  if (role === 'admin' && !event.deadline) html += `<button class="${saved ? '' : 'primary'}" data-edit="${event.id}">Ubah jadwal</button>`;
  if (saved && role === 'admin') html += '<button class="primary" id="notify-team">Kabari pekerja</button>';
  html += '</footer>';
  $('#detail-content').innerHTML = html;
  openDialog('details');
}
function showProject(id) {
  const project = projects[id];
  if (!project || (role === 'worker' && !project.members.includes('Budi'))) return;
  const team = demoProjects.find(item => item.id === id).assignments;
  const own = role === 'worker' ? team.find(item => item.name === 'Budi') : null;
  $('#detail-content').innerHTML = dialogHeading(project.name, 'details', 'Detail project').replace('id="details-title"', 'id="detail-title"') +
    `<p class="status-label">${project.status}</p><dl class="detail-block"><dt>Klien</dt><dd>${esc(project.client)}</dd>
      <dt>Tim project</dt><dd>${team.map(item => esc(item.name + ' · ' + item.roles)).join('<br>')}</dd>
      ${own ? `<dt>Fee saya</dt><dd>Rp${own.fee.toLocaleString('id-ID')} · ${own.fee ? 'Belum dibayar' : 'Tanpa bayaran'}</dd>` : ''}</dl>
    <div class="agenda-items" style="margin-top:16px">${visibleEvents().filter(event => event.project === id).map(eventCard).join('')}</div>`;
  openDialog('details');
}
function clearErrors() {
  $('#form-error').hidden = true;
  document.querySelectorAll('.field-error').forEach((node) => node.textContent = '');
  document.querySelectorAll('[aria-invalid]').forEach((node) => node.removeAttribute('aria-invalid'));
}
function readForm() {
  return { id: editingId || 'new', project: $('#project').value, name: $('#event-name').value.trim(), date: $('#start-date').value, end: $('#end-date').value, allDay: $('#all-day').checked, time: $('#all-day').checked ? '' : $('#start-time').value, endTime: $('#all-day').checked ? '' : $('#end-time').value, zone: $('#timezone').value, location: $('#location').value.trim(), notes: $('#notes').value.trim() };
}
function stamp(date, time, zone) { return Date.parse(`${date}T${time}:00${zones[zone].offset}`); }
function warningsFor(item) {
  const warnings = [];
  for (const other of events) {
    if (other.id === editingId) continue;
    const shared = projects[item.project].members.filter((person) => projects[other.project].members.includes(person));
    if (!shared.length) continue;
    const overlapDays = item.date <= other.end && item.end >= other.date;
    if (item.allDay || other.allDay || !item.endTime || !other.endTime || !item.time || !other.time) {
      if (overlapDays) warnings.push(`${shared.join(' dan ')} memiliki kegiatan lain pada hari yang sama, ${other.name} (${projects[other.project].name}).`);
      continue;
    }
    const overlaps = stamp(item.date, item.time, item.zone) < stamp(other.end, other.endTime, other.zone) && stamp(item.end, item.endTime, item.zone) > stamp(other.date, other.time, other.zone);
    if (overlaps) warnings.push(`Waktu bentrok untuk ${shared.join(' dan ')} dengan ${other.name} (${projects[other.project].name}), ${when(other)}.`);
  }
  return warnings;
}
function updateForm() {
  $('#time-fields').hidden = $('#all-day').checked;
  $('#participants').textContent = `Seluruh anggota otomatis ikut · ${projects[$('#project').value].members.join(' dan ')}.`;
  const item = readForm();
  const warnings = item.date && item.end ? warningsFor(item) : [];
  $('#schedule-warning').hidden = warnings.length === 0;
  $('#schedule-warning').textContent = warnings.join(' ') + (warnings.length ? ' Jadwal tetap dapat disimpan.' : '');
}
function editEvent(id) {
  if (role !== 'admin') return;
  const event = events.find((item) => item.id === id);
  editingId = event?.id || null;
  const item = event || { project: 'a', name: '', date: '2026-11-27', end: '2026-11-27', time: '', endTime: '', zone: 'Asia/Jakarta', allDay: true, location: '', notes: '' };
  $('#editor-title').textContent = event ? 'Ubah kegiatan' : 'Tambah kegiatan';
  $('#project').value = item.project;
  $('#project').disabled = Boolean(event);
  $('#event-name').value = item.name;
  $('#start-date').value = item.date;
  $('#end-date').value = item.end;
  $('#start-time').value = item.time;
  $('#end-time').value = item.endTime;
  $('#all-day').checked = item.allDay;
  $('#timezone').value = item.zone;
  $('#location').value = item.location;
  $('#notes').value = item.notes;
  clearErrors(); updateForm(); openDialog('editor');
}
function validate(item) {
  const errors = [];
  function error(input, message, target) { $(input).setAttribute('aria-invalid', 'true'); if (target) $(target).textContent = message; errors.push(message); }
  if (!item.name) error('#event-name', 'Isi nama kegiatan.', '#name-error');
  if (!item.date) error('#start-date', 'Isi tanggal mulai.', '#date-error');
  if (!item.end) error('#end-date', 'Isi tanggal akhir.', '#date-error');
  if (item.date && item.end && item.end < item.date) error('#end-date', 'Tanggal akhir harus sama atau sesudah tanggal mulai.', '#date-error');
  if (!item.allDay && !item.time) error('#start-time', 'Isi jam mulai atau pilih Sepanjang hari.', '#time-error');
  if (!item.allDay && item.time && item.endTime && stamp(item.end, item.endTime, item.zone) <= stamp(item.date, item.time, item.zone)) error('#end-time', 'Waktu selesai harus sesudah waktu mulai.', '#time-error');
  return errors;
}
function reviewChange() {
  clearErrors(); candidate = readForm();
  const errors = validate(candidate);
  if (errors.length) { $('#form-error').textContent = errors.join(' '); $('#form-error').hidden = false; $('#form-error').focus(); return; }
  const old = events.find((item) => item.id === editingId);
  const warnings = warningsFor(candidate);
  $('#confirm-content').innerHTML = dialogHeading(old ? 'Tinjau perubahan' : 'Tinjau kegiatan', 'confirm', projects[candidate.project].name) + `<div class="detail-block"><h3>${esc(candidate.name)}</h3>${old ? `<dl><dt>Jadwal lama</dt><dd>${esc(when(old))}</dd><dt>Jadwal baru</dt><dd>${esc(when(candidate))}</dd></dl>` : `<p>${esc(when(candidate))}</p>`}<p class="muted">${esc(candidate.location || 'Lokasi belum ditentukan')}</p></div>${warnings.length ? `<p class="alert warning">${esc(warnings.join(' '))} Jadwal tetap dapat disimpan.</p>` : ''}<p class="form-help">Perubahan muncul di kalender seluruh pekerja project.</p><footer class="dialog-footer"><button id="back-to-editor">Kembali</button><button id="save-event" class="primary">Simpan jadwal</button></footer>`;
  openDialog('confirm');
}
function saveEvent() {
  if (role !== 'admin' || !candidate) return;
  const old = events.find((event) => event.id === editingId);
  const updated = { ...candidate, id: old?.id || `demo-${crypto.randomUUID()}` };
  lastChange = { old: old ? structuredClone(old) : null, updated: structuredClone(updated) };
  events = old ? events.map((event) => event.id === old.id ? updated : event) : [...events, updated];
  candidate = null;
  const parts = updated.date.split('-').map(Number); year = parts[0]; month = parts[1] - 1;
  render(); showDetails(updated.id, true);
}
function showRecipients() {
  if (role !== 'admin' || !lastChange) return;
  const names = projects[lastChange.updated.project].members;
  $('#message-content').innerHTML = dialogHeading('Kabari pekerja', 'messages', 'WhatsApp manual').replace('id="messages-title"', 'id="message-title"') + '<p class="muted">Periksa pesan tiap pekerja, lalu kirim melalui WhatsApp.</p>' + names.map((name) => `<div class="person"><div><strong>${name}</strong><p>${name === 'Budi' ? '08•• •••• 1204 · Nomor contoh' : 'Nomor belum tersedia'}</p></div><button data-recipient="${name}">${name === 'Budi' ? 'Lihat pesan' : 'Lihat kendala'}</button></div>`).join('') + '<footer class="dialog-footer"><button data-close="messages">Selesai</button></footer>';
  openDialog('messages');
}
function showMessage(name) {
  if (role !== 'admin' || !lastChange || !projects[lastChange.updated.project].members.includes(name)) return;
  const { old, updated } = lastChange;
  if (name === 'Citra') {
    $('#message-content').innerHTML = dialogHeading('Nomor belum tersedia', 'messages', 'Citra').replace('id="messages-title"', 'id="message-title"') + '<p>Lengkapi nomor WhatsApp Citra melalui profil pekerja untuk membuka chat. Jadwal terbaru sudah tersedia di kalender aplikasi.</p><footer class="dialog-footer"><button id="back-to-recipients">Kembali</button></footer>';
  } else {
    const body = `Halo ${name}, ${old ? 'ada perubahan jadwal' : 'ada jadwal baru'} untuk project ${projects[updated.project].name}.\n\nKegiatan: ${updated.name}\n${old ? `Sebelumnya: ${when(old)}\n` : ''}Jadwal terbaru: ${when(updated)}\nLokasi: ${updated.location || 'Belum ditentukan'}\n\nLihat jadwal terkini di aplikasi:\n[tautan project]\n\nTerima kasih.`;
    $('#message-content').innerHTML = dialogHeading('Pesan untuk Budi', 'messages', '08•• •••• 1204 · Nomor contoh').replace('id="messages-title"', 'id="message-title"') + `<div class="message">${esc(body)}</div><p class="form-help">Tekan Kirim di WhatsApp setelah memeriksa pesan.</p><p class="form-help">Preview memakai nomor dan tautan contoh.</p><footer class="dialog-footer"><button id="back-to-recipients">Kembali</button><button class="primary" disabled>Buka WhatsApp</button></footer>`;
  }
}
$('#event-form').addEventListener('submit', (event) => { event.preventDefault(); reviewChange(); });
$('#event-form').addEventListener('input', updateForm);
$('#role').addEventListener('change', (event) => { role = event.target.value; closeDialogs(); render(); });
$('#reset').addEventListener('click', () => { closeDialogs(); events = structuredClone(seedEvents); lastChange = null; candidate = null; year = 2026; month = 10; render(); toast('Data contoh dikembalikan ke awal.'); });
$('#month-view').addEventListener('click', () => { display = 'month'; render(); });
$('#agenda-view').addEventListener('click', () => { display = 'agenda'; render(); });
$('#prev-month').addEventListener('click', () => { const date = new Date(year, month - 1, 1); year = date.getFullYear(); month = date.getMonth(); render(); });
$('#next-month').addEventListener('click', () => { const date = new Date(year, month + 1, 1); year = date.getFullYear(); month = date.getMonth(); render(); });
$('#today').addEventListener('click', () => { year = 2026; month = 10; render(); });
$('#add-event').addEventListener('click', () => editEvent(null));
document.addEventListener('click', (event) => {
  const control = event.target.closest('button');
  if (!control) return;
  if (control.dataset.close) $(`#${control.dataset.close}`).close();
  if (control.dataset.event) showDetails(control.dataset.event);
  if (control.dataset.day) showDay(control.dataset.day);
  if (control.dataset.edit) editEvent(control.dataset.edit);
  if (control.dataset.project) showProject(control.dataset.project);
  if (control.dataset.recipient) showMessage(control.dataset.recipient);
  if (control.id === 'back-to-editor') openDialog('editor');
  if (control.id === 'save-event') saveEvent();
  if (control.id === 'notify-team' || control.id === 'back-to-recipients') showRecipients();
  if (control.dataset.nav && control.dataset.nav !== 'Kalender') {
    const next = control.dataset.nav;
    if (next === 'Lainnya') openDialog('more-menu');
    else if (next === 'Pekerja' || next === 'Akun') location.href = 'prototype-akun.html?layar=' + next + (role === 'worker' ? '&contoh=Budi' : '');
    else location.href = 'prototype-pembayaran.html?role=' + role + '&dari=Kalender&screen=' + next;
  }
});
$('#role').value = role;
render();
if (role === 'admin' && calendarQuery.get('aksi') === 'tambah') editEvent(null);
else if (calendarQuery.has('event')) showDetails(calendarQuery.get('event'));
