const dashboardDate = '2026-11-24';
const dashboardStatuses = ['Belum mulai', 'Berjalan', 'Ditunda', 'Selesai'];

const createProjectLinks = `<p class="home-meta">Pilih ukuran untuk mencoba alur buat project di Figma.</p>
<div class="home-footer">
  <a class="primary home-link" href="https://www.figma.com/proto/MJOrhU30kvVHWbteoKCUJo?node-id=8-308&amp;starting-point-node-id=8%3A308" target="_blank" rel="noopener">Prototype HP</a>
  <a class="home-link" href="https://www.figma.com/proto/MJOrhU30kvVHWbteoKCUJo?node-id=8-185&amp;starting-point-node-id=8%3A185" target="_blank" rel="noopener">Prototype PC</a>
</div>`;

function dashboardMarkup({ projects, worker, action, open, escape, account }) {
  const admin = !worker;
  const dated = date => `<time datetime="${date}">${demoDate(date)}</time>`;
  const context = project => projectContext[project.id];
  const money = value => 'Rp' + value.toLocaleString('id-ID');
  const live = projects.filter(project => !project.archived);
  const active = live.filter(project => project.status !== 'Selesai');
  const overdue = active.filter(project => context(project).deadline && context(project).deadline < dashboardDate)
    .sort((a, b) => context(a).deadline.localeCompare(context(b).deadline));
  const deadlines = active.filter(project => context(project).deadline >= dashboardDate)
    .sort((a, b) => context(a).deadline.localeCompare(context(b).deadline));
  const agenda = live.flatMap(project => demoSchedule(project.id).map(event => ({ ...event, project })))
    .filter(event => event.end >= dashboardDate)
    .sort((a, b) => a.date.localeCompare(b.date));
  const fees = projects.flatMap(project => project.assignments.map(assignment => ({ project, ...assignment })));
  const outstanding = fees.filter(assignment => assignment.fee > 0 && !assignment.paid);
  const total = rows => rows.reduce((sum, assignment) => sum + assignment.fee, 0);
  const feeTotal = total(fees);
  const paidTotal = total(fees.filter(assignment => assignment.paid));
  const unpaidTotal = total(outstanding);
  const paidPercent = feeTotal ? Math.round(paidTotal / feeTotal * 1000) / 10 : null;
  const classFor = status => ['neutral', 'running', 'paused', 'done'][dashboardStatuses.indexOf(status)];

  const section = (title, body, footer, className) => `<section id="${className}" class="home-panel ${className} home-glass" tabindex="-1">
    <h2>${title}</h2>${body}${footer ? `<div class="home-footer">${footer}</div>` : ''}</section>`;
  const empty = message => `<p class="home-empty">${message}</p>`;
  const projectRow = (project, detail, badge, actionName) => `<li class="home-row">
    <div><h3>${escape(project.name)}</h3>${detail}${badge}</div>
    ${open(project, 'Buka', actionName)}</li>`;
  const status = project => `<span class="home-status ${classFor(project.status)}">${project.status}</span>`;
  const schedule = section(admin ? 'Jadwal terdekat' : 'Jadwal saya',
    agenda.length ? `<ul class="home-list">${agenda.slice(0, admin ? 3 : 2).map(event => `<li class="home-event">
      <time class="home-date" datetime="${event.date}"><strong>${Number(event.date.slice(-2))}</strong><span>${demoDate(event.date).split(' ')[1]}</span></time>
      <div><h3>${event.title}</h3><p>${escape(event.project.name)} · ${event.time}</p>
      ${event.location ? `<p>${event.location}</p>` : ''}
      ${event.project.status === 'Ditunda' ? status(event.project) : ''}</div>
    </li>`).join('')}</ul>` : empty('Belum ada kegiatan terjadwal.'),
    action('Kalender', 'Buka kalender'), 'home-schedule');
  const upcoming = [...agenda, ...deadlines.map(project => ({
    id: 'deadline-' + project.id, date: context(project).deadline,
    title: 'Deadline ' + project.name, project, deadline: true,
  }))].sort((a, b) => a.date.localeCompare(b.date));
  const preview = upcoming.slice(0, 3);
  const nextDeadline = upcoming.find(event => event.deadline);
  if (nextDeadline && !preview.includes(nextDeadline)) preview[preview.length - 1] = nextDeadline;
  const adminSchedule = section('Jadwal & Deadline Terdekat', preview.length ?
    `<ul class="home-list home-agenda">${preview.map(event =>
      `<li>${agendaRow({
        ...event, project: event.deadline ? event.project.client : event.project.name,
        crew: event.project.assignments.map(assignment => assignment.name),
        delayed: event.project.status === 'Ditunda', color: event.project.id,
      }, escape, { tag: 'a', attributes: `href="prototype-kalender.html?mode=agenda&amp;event=${encodeURIComponent(event.id)}&amp;dari=Beranda"` })}</li>`,
    ).join('')}</ul>` : empty('Belum ada jadwal atau deadline mendatang.'),
    '<a class="home-link" href="prototype-kalender.html?mode=agenda&amp;dari=Beranda">Buka agenda</a>', 'home-schedule');
  const deadlinesPanel = section('Deadline terdekat',
    deadlines.length ? `<ul class="home-list">${deadlines.slice(0, 3).map(project =>
      projectRow(project, `<p>${dated(context(project).deadline)}</p>`, status(project), 'Buka detail deadline ' + project.name)).join('')}</ul>` : empty('Tidak ada deadline mendatang.'),
    '', 'home-deadlines');
  const attention = section('Perlu perhatian',
    overdue.length ? `<ul class="home-list">${overdue.slice(0, 3).map(project => projectRow(
      project, `<p>Deadline ${dated(context(project).deadline)}</p>`, '<span class="home-status late">Lewat deadline</span> ' + status(project), 'Buka ' + project.name,
    )).join('')}</ul>${overdue.length > 3 ? `<p class="home-meta">Menampilkan 3 dari ${overdue.length} project terlambat.</p>` : ''}`
      : empty('Tidak ada project yang lewat deadline.'),
    '', 'home-attention');

  const assignmentsByWorker = Object.entries(active.reduce((counts, project) => {
    for (const assignment of project.assignments) counts[assignment.name] = (counts[assignment.name] ?? 0) + 1;
    return counts;
  }, Object.create(null))).sort(([a, countA], [b, countB]) => countB - countA || a.localeCompare(b));
  const workload = section('Beban project pekerja',
    `<p class="home-meta">Project yang belum selesai di luar arsip</p>${assignmentsByWorker.length ?
      `<ul class="home-list">${assignmentsByWorker.slice(0, 4).map(([name, count]) => `<li class="home-row">
        <span>${escape(name)}</span><strong>${count} project</strong></li>`).join('')}</ul>` : empty('Belum ada penugasan aktif.')}`,
    action('Pekerja', 'Lihat pekerja'), 'home-workload');

  const payments = admin ? section('Rincian belum dibayar',
    outstanding.length ? `<p class="home-meta">${outstanding.length} penugasan · ${new Set(outstanding.map(row => row.name)).size} pekerja</p>
      <ul class="home-list">${outstanding.slice(0, 3).map(row => `<li class="home-row">
        <div><h3>${escape(row.name)}</h3><p>${escape(row.project.name)}${row.project.archived ? ' · Arsip' : ''}</p></div>
        ${open(row.project, money(row.fee), `Buka pembayaran ${row.name} di ${row.project.name}`, row.name)}
      </li>`).join('')}</ul>` : empty('Tidak ada fee yang belum dibayar.'),
    action('Rekap', 'Buka rekap'), 'home-payments') : section('Fee saya',
    `<p class="home-meta">Semua penugasan saya · Termasuk arsip</p>
      <dl class="home-fees">
        <div class="fee-unpaid"><dt>Belum dibayar</dt><dd>${summaryCount(unpaidTotal, 'Rp')}</dd></div>
        <div><dt>Sudah dibayar</dt><dd>${summaryCount(paidTotal, 'Rp')}</dd></div>
        <div><dt>Total fee</dt><dd>${summaryCount(feeTotal, 'Rp')}</dd></div>
      </dl>`, action('Riwayat', 'Buka riwayat'), 'home-payments');
  const myProjects = worker ? section('Project aktif saya',
    active.length ? `<ul class="home-list">${active.map(project => {
      const own = project.assignments[0];
      const payment = !own.fee ? 'Tanpa bayaran' : own.paid ? 'Sudah dibayar' : 'Belum dibayar';
      return projectRow(project,
        `<p>${escape(own.roles)}</p><p>${money(own.fee)} · ${payment}${own.paid && own.date ? ' · ' + dated(own.date) : ''}</p>`,
        status(project), 'Buka ' + project.name,
      );
    }).join('')}</ul>` : empty('Belum ada project aktif untuk akun ini.'), '', 'home-my-projects') : '';
  const quickSummary = admin ? `<div class="home-summary" aria-label="Ringkasan Beranda">
    <section class="home-metric home-total home-glass">
      <div class="metric-heading">
        <h2>Total fee project</h2>
        <span class="metric-symbol symbol-currency" aria-hidden="true">Rp</span>
      </div>
      <strong class="metric-amount">${summaryCount(feeTotal, 'Rp')}</strong>
      <div class="metric-footer"><p class="home-meta">${projects.length} project · Termasuk arsip</p></div>
    </section>
    <section class="home-metric home-paid home-glass">
      <div class="metric-heading">
        <h2>Sudah dibayar</h2>
        <span class="metric-symbol symbol-paid" aria-hidden="true"></span>
      </div>
      <strong class="metric-amount">${summaryCount(paidTotal, 'Rp')}</strong>
      <div class="metric-footer metric-progress">
        <p class="home-meta">${paidPercent === null ? 'Belum ada fee tercatat' : paidPercent.toLocaleString('id-ID') + '% dari total fee'}</p>
        ${paidPercent === null ? '' : `<progress class="home-progress" value="${paidTotal}" max="${feeTotal}" aria-label="Proporsi fee yang sudah dibayar"></progress>`}
      </div>
    </section>
    <section class="home-metric home-unpaid home-glass">
      <div class="metric-heading">
        <h2>Belum dibayar</h2>
        <span class="metric-symbol symbol-unpaid" aria-hidden="true">!</span>
      </div>
      <strong class="metric-amount">${summaryCount(unpaidTotal, 'Rp')}</strong>
      <div class="metric-footer">
        ${action('Tunggakan', 'Lihat rincian', 'metric-link metric-details')}
      </div>
    </section>
    <section class="home-metric home-status-card home-glass">
      <div class="metric-heading">
        <div><h2>Status pekerjaan</h2><p class="home-meta">${live.length} project di luar arsip</p></div>
        <span class="metric-symbol symbol-status" aria-hidden="true"></span>
      </div>
      <dl class="home-stats">${dashboardStatuses.map(label => `<div>
        <dt class="${classFor(label)}">${label}</dt><dd>${summaryCount(live.filter(project => project.status === label).length)}</dd>
      </div>`).join('')}</dl>
      <div class="metric-footer"><a class="metric-link metric-deadline" href="#home-attention">${overdue.length} lewat deadline <span aria-hidden="true">→</span></a></div>
    </section>
  </div>` : '';

  return `<div class="home">
    <header class="home-header">
      <div><h1 tabindex="-1">${admin ? 'Beranda' : 'Beranda · ' + escape(worker)}</h1>
      <p>${admin ? 'Ringkasan operasional studio & jadwal project' : 'Jadwal, project, dan fee saya'}</p></div>
      ${admin ? `<div class="home-header-actions">
        <a class="home-link" href="prototype-kalender.html?mode=agenda&amp;aksi=tambah&amp;dari=Beranda">＋ Jadwalkan kegiatan</a>
        ${action('Buat project', 'Buat project', 'primary')}</div>` : account}
    </header>
    ${quickSummary}<div class="home-grid ${admin ? 'home-admin' : 'home-worker'}">
      ${admin ? adminSchedule + '<div class="home-side">' + attention + payments + workload + '</div>' :
        schedule + myProjects + (overdue.length ? attention : '') + deadlinesPanel + payments}
    </div>
  </div>`;
}
