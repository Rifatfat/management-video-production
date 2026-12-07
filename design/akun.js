const $ = selector => document.querySelector(selector);
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]));
const sampleProjects = demoProjects.map(project => ({
  ...project, month: project.entered.slice(0, 7),
  members: Object.fromEntries(project.assignments.map(assignment => [
    assignment.name, [assignment.roles, 'Rp' + assignment.fee.toLocaleString('id-ID')],
  ])),
}));
const demoUsers = [
  { id: 'admin', name: 'Admin Demo', email: 'admin@example.test', password: 'Demo-Admin', admin: true },
  { id: 'Budi', name: 'Budi', email: 'budi@example.test', password: 'Demo-Budi', temporary: true },
  { id: 'Citra', name: 'Citra', email: 'citra@example.test', password: 'Demo-Citra', temporary: true },
];
// shortcut: akun dan password fiktif hanya hidup di tab ini. Auth server mengikuti PRD saat implementasi.
const users = structuredClone(demoUsers);
const audit = [];
let user = null;
let pending = null;
let view = 'Beranda';
let profile = null;
let projectDetail = null;
let historyFilters = { name: '', month: '', status: '' };
const query = new URLSearchParams(location.search);
const nextAfterLogin = query.get('layar');
const projectsFor = worker => sampleProjects.filter(project => Object.hasOwn(project.members, worker.id));
const statusLabel = worker => worker.inactive ? 'Nonaktif' : 'Aktif';
const demoLinks = {
  Project: 'prototype-pembayaran.html',
  Kalender: 'prototype-kalender.html',
  Rekap: 'prototype-pembayaran.html?screen=Rekap',
};

function passwordField(id, label, autocomplete) {
  return `<label for="${id}">${label}</label>
    <div class="password-row">
      <input id="${id}" name="${id}" type="password" autocomplete="${autocomplete}" required aria-describedby="${id}-error">
      <button type="button" data-reveal="${id}" aria-controls="${id}" aria-label="Lihat ${label.toLowerCase()}">Lihat</button>
    </div><p class="field-error" id="${id}-error" role="alert"></p>`;
}

function authScreen(message = '') {
  $('#workspace').hidden = true;
  $('#expire').hidden = true;
  $('#auth').hidden = false;
  const title = pending ? 'Ganti password sementara' : 'Masuk';
  document.title = title + ' — Management Video Production';
  $('#auth .auth-card').innerHTML = `
    <div class="brand">Management<span>Video Production</span></div>
    <h1 tabindex="-1">${title}</h1>
    ${message ? `<p class="alert warning" role="status">${escapeHtml(message)}</p>` : ''}
    ${pending ? `<p class="form-help">${escapeHtml(pending.email)}</p>
      <form id="change-form">
        <input type="email" name="email" autocomplete="username" value="${escapeHtml(pending.email)}" hidden>
        ${passwordField('new-password', 'Password baru', 'new-password')}
        ${passwordField('confirm-password', 'Ulangi password baru', 'new-password')}
        <button class="primary">Simpan dan masuk</button>
        <button type="button" class="quiet" data-logout>Kembali ke login</button>
      </form>` : `<form id="login-form">
        <label for="email">Email</label>
        <input id="email" name="email" type="email" autocomplete="username" required>
        ${passwordField('password', 'Password', 'current-password')}
        <button class="primary">Masuk</button>
        <p class="form-help">Perlu bantuan akses? Hubungi admin.</p>
      </form>
      <div class="demo-choices"><p class="account-meta">Isi akun contoh</p>
        <button type="button" data-example="admin">Admin</button>
        <button type="button" data-example="Budi">Budi</button>
      </div>`}
  `;
  $('#auth h1').focus();
}

function startSession(account) {
  user = account;
  pending = null;
  view = account.admin && ['Pekerja', 'Akun'].includes(nextAfterLogin) ? nextAfterLogin : 'Beranda';
  if (!account.admin && nextAfterLogin === 'Akun') view = 'Akun';
  profile = null;
  projectDetail = null;
  historyFilters = { name: '', month: '', status: '' };
  swapPage(render);
}

function page(title, description, action = '') {
  return `<header class="page-header">
    <div><h1 tabindex="-1">${title}</h1>${description ? `<p class="eyebrow">${description}</p>` : ''}</div>
    ${user.admin ? action : '<button class="mobile-account" data-view="Akun">Akun</button>'}
  </header>`;
}

function directory() {
  return page('Pekerja', 'Akun dan project yang ditangani', '<button class="primary" data-create>Buat akun</button>') +
    `<div class="account-grid">${users.filter(worker => !worker.admin).map(worker => `
      <article class="account-card account-row">
        <div><h2>${escapeHtml(worker.name)}</h2><p class="account-meta">${escapeHtml(worker.email)}</p>
          <p class="account-meta ${worker.inactive ? 'status-off' : 'status-active'}">${statusLabel(worker)} · ${projectsFor(worker).length} project</p></div>
        <button data-worker="${worker.id}" aria-label="Lihat profil ${escapeHtml(worker.name)}">Lihat profil</button>
      </article>`).join('')}</div>`;
}

function workerProfile() {
  const assigned = projectsFor(profile);
  const changes = audit.filter(entry => entry.worker === profile.id);
  return `<button class="quiet" data-view="Pekerja">‹ Kembali ke pekerja</button>` +
    page(escapeHtml(profile.name), statusLabel(profile)) +
    `<div class="account-grid">
      <section class="account-card">
        <h2>Akses akun</h2><p class="account-meta">${escapeHtml(profile.email)}</p>
        <p class="account-meta">${profile.phone ? 'WhatsApp · ' + escapeHtml(profile.phone) : 'Nomor WhatsApp belum tersedia'}</p>
        ${profile.temporary && !profile.inactive ? '<p class="account-meta">Menunggu penggantian password sementara</p>' : ''}
        ${profile.inactive ? '<p class="form-help">Akun tidak dapat login atau menerima penugasan baru.</p>' :
          '<div class="account-actions"><button data-reset-password>Reset password</button><button data-disable>Nonaktifkan akun</button></div>'}
      </section>
      <section class="account-card"><h2>Project yang ditangani</h2>${assigned.length ?
        `<ul>${assigned.map(project => `<li>${project.name} · ${project.status}</li>`).join('')}</ul>` :
        '<p class="account-meta">Belum ada project.</p>'}</section>
      <section class="account-card"><h2>Riwayat tindakan akun</h2>${changes.length ?
        `<ul>${changes.map(entry => `<li>${entry.action}<p class="account-meta">${entry.admin} · ${entry.at}</p></li>`).join('')}</ul>` :
        '<p class="account-meta">Belum ada tindakan pada sesi demo ini.</p>'}</section>
    </div>`;
}

function workerProjectCards(projects) {
  return projects.length ? projects.map(project => {
    const [roles, fee] = project.members[user.id];
    return `<article class="account-card account-row"><div><h2>${project.name}</h2>
      <p class="account-meta">${project.status} · ${roles}</p><p>${fee} · ${fee === 'Rp0' ? 'Tanpa bayaran' : 'Belum dibayar'}</p></div>
      <button data-project="${project.name}">Buka ${project.name}</button></article>`;
  }).join('') : '<div class="empty-state">Belum ada project pada daftar ini.</div>';
}

function historyResults() {
  const { name, month, status } = historyFilters;
  return workerProjectCards(projectsFor(user).filter(project =>
    project.name.toLowerCase().includes(name.trim().toLowerCase()) &&
    (!month || project.month === month) && (!status || project.status === status)));
}

function workerHistory() {
  return page('Riwayat', 'Project saya · Termasuk arsip') + `<div class="account-grid">
    <section class="account-card" aria-label="Filter riwayat">
      <label for="find-project">Nama project</label>
      <input id="find-project" type="search" data-history="name" value="${escapeHtml(historyFilters.name)}">
      <div class="form-grid"><div><label for="month-entered">Bulan masuk</label>
      <input id="month-entered" type="month" data-history="month" value="${historyFilters.month}"></div>
      <div><label for="work-status">Status pekerjaan</label>
      <select id="work-status" data-history="status"><option value="">Semua status</option>${['Belum mulai', 'Berjalan', 'Ditunda', 'Selesai'].map(status =>
        `<option ${historyFilters.status === status ? 'selected' : ''}>${status}</option>`).join('')}</select></div></div>
    </section><div id="history-results" class="account-grid" aria-live="polite">${historyResults()}</div></div>`;
}

function workerProject() {
  const [roles, fee] = projectDetail.members[user.id];
  return `<button class="quiet" data-view="${view}">‹ Kembali ke ${view.toLowerCase()}</button>` +
    page(projectDetail.name, projectContext[projectDetail.id].client + ' · ' + projectDetail.status) + `<div class="account-grid">
      <section class="account-card"><h2>Fee saya</h2><p class="account-meta">${roles}</p>
        <p>${fee} · ${fee === 'Rp0' ? 'Tanpa bayaran' : 'Belum dibayar'}</p></section>
      ${projectContextMarkup(projectDetail.id)}
      <section class="account-card"><h2>Tim project</h2><ul>${Object.entries(projectDetail.members).map(([name, [teamRoles]]) =>
        `<li>${name} · ${teamRoles}</li>`).join('')}</ul></section>
    </div>`;
}

function dashboard() {
  const visible = user.admin ? sampleProjects : projectsFor(user).map(project => ({
    ...project, assignments: project.assignments.filter(assignment => assignment.name === user.id),
  }));
  return dashboardMarkup({
    projects: visible,
    worker: user.admin ? null : user.name,
    escape: escapeHtml,
    account: '<button class="mobile-account" data-view="Akun">Akun</button>',
    action(target, label, style = '') {
      const route = {
        Arsip: '<a class="home-link" href="prototype-pembayaran.html?screen=archive">Buka arsip</a>',
        Tunggakan: '<a class="home-link" href="prototype-pembayaran.html?screen=unpaid">Lihat belum dibayar</a>',
        'Buat project': '<button class="primary" data-create-project>Buat project</button>',
      };
      return route[target] ?? `<button class="${style}" data-view="${target}">${label}</button>`;
    },
    open(project, label, name, assignee = '') {
      if (user.admin) return `<a class="home-link" href="prototype-pembayaran.html?screen=Beranda&amp;project=${project.id}${assignee ? '&amp;pekerja=' + encodeURIComponent(assignee) : ''}" aria-label="${escapeHtml(name)}">${label}</a>`;
      return `<button data-project="${escapeHtml(project.name)}" aria-label="${escapeHtml(name)}">${label}</button>`;
    },
  });
}

function render() {
  $('#auth').hidden = true;
  $('#auth .auth-card').replaceChildren();
  $('#workspace').hidden = false;
  $('#expire').hidden = false;
  const items = user.admin ? ['Beranda', 'Project', 'Kalender', 'Pekerja', 'Rekap'] : ['Beranda', 'Kalender', 'Riwayat'];
  const mobile = user.admin ? ['Beranda', 'Project', 'Kalender', 'Lainnya'] : items;
  paintNavigation($('#desktop-nav'), items, view);
  paintNavigation($('#mobile-nav'), mobile, user.admin && ['Pekerja', 'Rekap', 'Akun'].includes(view) ? 'Lainnya' : view);
  document.title = view + ' — Management Video Production';
  let content;
  if (view === 'Pekerja') content = profile ? workerProfile() : directory();
  else if (projectDetail) content = workerProject();
  else if (view === 'Riwayat') content = workerHistory();
  else if (view === 'Akun') content = page('Akun', escapeHtml(user.name)) +
    `<section class="account-card"><p>${escapeHtml(user.email)}</p><div class="account-actions"><button data-logout>Keluar</button></div></section>`;
  else if (view === 'Kalender' && !user.admin) {
    const schedule = projectsFor(user).flatMap(project => {
      const items = demoSchedule(project.id);
      const deadline = projectContext[project.id].deadline;
      if (deadline) items.push({ date: deadline, title: 'Deadline ' + project.name, deadline: true });
      return items.map(event => ({ ...event, project }));
    }).sort((a, b) => a.date.localeCompare(b.date));
    content = page('Kalender', 'Jadwal & deadline saya') + `<div class="agenda-items">${schedule.map(event => agendaRow({
      ...event, project: event.deadline ? event.project.client : event.project.name,
      crew: Object.keys(event.project.members), delayed: event.project.status === 'Ditunda', color: event.project.id,
    }, escapeHtml, { tag: 'button', attributes: `type="button" data-project="${escapeHtml(event.project.name)}"` })).join('') ||
      '<div class="empty-state">Belum ada jadwal.</div>'}</div>`;
  } else content = dashboard();
  $('#main').innerHTML = view === 'Beranda' && !projectDetail ? content : `<div class="page-fade">${content}</div>`;
  $('#main h1').focus();
}

function showDialog(title, body) {
  $('#dialog-content').innerHTML = `<div class="dialog-heading"><h2 id="dialog-title">${title}</h2>
    <button class="square" type="button" data-close aria-label="Tutup">×</button></div>${body}`;
  if (!$('#dialog').open) $('#dialog').showModal();
  ($('#dialog-content input') ?? $('#dialog-content button')).focus();
}

function closeDialog() {
  $('#dialog').close();
}
$('#dialog').addEventListener('close', () => {
  if (!$('#dialog').open) $('#dialog-content').replaceChildren();
});

function logAction(worker, action) {
  const at = new Date().toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' });
  audit.unshift({ worker: worker.id, action, admin: user.name, at: at + ' WIB' });
}

function issuePassword(worker, action) {
  worker.password = 'Demo-' + crypto.randomUUID().slice(0, 8);
  worker.temporary = true;
  logAction(worker, action);
  profile = worker;
  render();
  showDialog('Password sementara', `<p class="form-help">Berikan email dan password ini langsung ke ${escapeHtml(worker.name)}. Password akan diminta untuk diganti saat login.</p>
    <dl class="detail-block"><dt>Email</dt><dd>${escapeHtml(worker.email)}</dd>
    <dt>Password sementara</dt><dd><code class="temp-password">${worker.password}</code></dd></dl>
    <p class="form-help">Password hanya ditampilkan di sini.</p>
    <footer class="dialog-footer"><button data-close>Selesai</button><button class="primary" data-test-login="${worker.id}">Coba login pekerja</button></footer>`);
}

function chooseView(next) {
  if (!user.admin && ['Project', 'Rekap', 'Pekerja', 'Lainnya'].includes(next)) return;
  if (next === 'Lainnya') {
    showDialog('Lainnya', '<div class="menu-actions"><button data-view="Pekerja">Pekerja</button><button data-view="Rekap">Rekap</button><button data-view="Akun">Akun</button></div>');
    return;
  }
  closeDialog();
  if (user.admin && Object.hasOwn(demoLinks, next)) {
    const url = new URL(demoLinks[next], location.href);
    url.searchParams.set('dari', view);
    location.href = url.href;
    return;
  }
  if (next === view && !profile && !projectDetail) return;
  swapPage(() => {
    view = next;
    profile = null;
    projectDetail = null;
    render();
  });
}

function fieldError(id, message) {
  const field = $('#' + id);
  field.setAttribute('aria-invalid', 'true');
  $('#' + id + '-error').textContent = message;
  field.focus();
}

function fillExample(account, revealPassword = false) {
  $('#email').value = account.email;
  if (revealPassword) $('#password').value = account.password;
  $('#password').focus();
}

document.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  const action = button.dataset;
  if (button.id === 'restart') location.href = location.pathname;
  if (button.id === 'expire') {
    user = pending = null;
    swapPage(() => authScreen('Sesi habis. Masuk lagi untuk melanjutkan.'));
  }
  if (action.close !== undefined) closeDialog();
  if (action.reveal) {
    const field = $('#' + action.reveal);
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    button.textContent = visible ? 'Sembunyikan' : 'Lihat';
    button.setAttribute('aria-label', button.textContent + ' ' + field.labels[0].textContent.toLowerCase());
  }
  if (action.example) {
    const seed = demoUsers.find(account => account.id === action.example);
    fillExample(seed, true);
  }
  if (action.logout !== undefined) {
    user = pending = null;
    swapPage(authScreen);
  }
  if (!user) return;
  if (action.view || action.nav) chooseView(action.view || action.nav);
  if (action.project && !user.admin) {
    swapPage(() => {
      projectDetail = projectsFor(user).find(project => project.name === action.project);
      render();
    });
  }
  if (!user.admin) return;
  if (action.createProject !== undefined) showDialog('Buat project', createProjectLinks);
  if (action.worker) {
    swapPage(() => {
      profile = users.find(worker => worker.id === action.worker && !worker.admin);
      render();
    });
  }
  if (action.create !== undefined) showDialog('Buat akun pekerja', `<form id="create-form">
    <label for="worker-name">Nama pekerja</label><input id="worker-name" name="name" maxlength="100" required aria-describedby="worker-name-error">
    <p class="field-error" id="worker-name-error" role="alert"></p>
    <label for="worker-email">Email</label><input id="worker-email" name="email" type="email" required aria-describedby="worker-email-error">
    <p class="field-error" id="worker-email-error" role="alert"></p>
    <label for="worker-phone">Nomor WhatsApp (opsional)</label><input id="worker-phone" name="phone" type="tel" maxlength="20">
    <footer class="dialog-footer"><button type="button" data-close>Batal</button><button class="primary">Buat akun</button></footer>
  </form>`);
  if (action.resetPassword !== undefined && profile && !profile.inactive) {
    showDialog('Reset password', `<p>Reset password ${escapeHtml(profile.name)}? Akses lama akan dihentikan. Pekerja akan memakai password sementara yang baru.</p>
      <footer class="dialog-footer"><button data-close>Batal</button><button class="primary" data-confirm-reset>Reset password</button></footer>`);
  }
  if (action.confirmReset !== undefined && profile && !profile.inactive) issuePassword(profile, 'Password direset');
  if (action.disable !== undefined && profile && !profile.inactive) {
    const running = projectsFor(profile).filter(project => project.status === 'Berjalan');
    showDialog('Nonaktifkan akun', `<p>${escapeHtml(profile.name)} tidak dapat masuk atau menerima penugasan baru. Riwayat project dan catatan fee tetap tersimpan.</p>
      ${running.length ? `<div class="alert warning"><strong>Masih ada project berjalan</strong><ul>${running.map(project => `<li>${project.name}</li>`).join('')}</ul></div>` : ''}
      <footer class="dialog-footer"><button data-close>Batal</button><button class="danger-action" data-confirm-disable>Nonaktifkan akun</button></footer>`);
  }
  if (action.confirmDisable !== undefined && profile && !profile.inactive) {
    profile.inactive = true;
    logAction(profile, 'Akun dinonaktifkan');
    closeDialog();
    render();
  }
  if (action.testLogin) {
    const worker = users.find(account => account.id === action.testLogin);
    closeDialog();
    user = null;
    swapPage(() => {
      authScreen();
      fillExample(worker, true);
    });
  }
});

document.addEventListener('submit', event => {
  const form = event.target;
  event.preventDefault();
  const fields = new FormData(form);
  if (form.id === 'login-form') {
    const email = fields.get('email').trim().toLowerCase();
    const account = users.find(candidate => candidate.email === email && candidate.password === fields.get('password'));
    if (!account) return fieldError('password', 'Email atau password salah. Coba lagi atau hubungi admin.');
    if (account.inactive) return fieldError('password', 'Akun nonaktif. Hubungi admin untuk bantuan.');
    if (account.temporary) {
      pending = account;
      swapPage(authScreen);
      return;
    }
    startSession(account);
  }
  if (form.id === 'change-form' && pending) {
    const password = fields.get('new-password');
    if (!password.trim() || password === pending.password) return fieldError('new-password', 'Gunakan password baru yang berbeda dari password sementara.');
    if (password !== fields.get('confirm-password')) return fieldError('confirm-password', 'Password belum sama. Periksa kembali isian ini.');
    pending.password = password;
    pending.temporary = false;
    startSession(pending);
  }
  if (form.id === 'create-form' && user?.admin) {
    const name = fields.get('name').trim();
    const email = fields.get('email').trim().toLowerCase();
    if (!name) return fieldError('worker-name', 'Isi nama pekerja.');
    if (users.some(account => account.email === email)) return fieldError('worker-email', 'Email ini sudah dipakai. Masukkan email lain.');
    const worker = { id: crypto.randomUUID(), name, email, phone: fields.get('phone').trim() };
    users.push(worker);
    issuePassword(worker, 'Akun dibuat');
  }
});

document.addEventListener('input', event => {
  const field = event.target;
  if (field.hasAttribute('aria-invalid')) {
    field.removeAttribute('aria-invalid');
    $('#' + field.id + '-error').textContent = '';
  }
  if (field.dataset.history) {
    historyFilters[field.dataset.history] = field.value;
    $('#history-results').innerHTML = historyResults();
  }
});

authScreen();
if (query.get('contoh') === 'Budi') fillExample(demoUsers.find(account => account.id === 'Budi'), true);
