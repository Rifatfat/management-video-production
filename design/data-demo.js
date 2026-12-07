const projectContext = {
  a: {
    client: 'Klien Demo',
    brief: 'Buat video profil usaha berdurasi 60–90 detik. Ambil gambar lokasi dan wawancara singkat, lalu siapkan versi review untuk klien.',
    deadline: '2026-11-29',
  },
  b: {
    client: 'Studio Demo',
    brief: 'Siapkan materi video untuk kampanye November.',
    deadline: '2026-11-23',
  },
};

const demoProjects = [
  { id: 'a', name: 'Profil Usaha', client: projectContext.a.client, entered: '2026-11-14', status: 'Berjalan', archived: false,
    assignments: [
      { name: 'Budi', roles: 'Editor · Videografer', fee: 1500000, paid: false, date: '', method: '', note: '' },
      { name: 'Citra', roles: 'Talent', fee: 500000, paid: false, date: '', method: '', note: '' },
    ], history: [] },
  { id: 'b', name: 'Kampanye November', client: projectContext.b.client, entered: '2026-11-10', status: 'Ditunda', archived: false,
    assignments: [{ name: 'Citra', roles: 'Talent', fee: 0, paid: false, date: '', method: '', note: '' }], history: [] },
];

const seedEvents = [
  { id: 'shoot', project: 'a', name: 'Shooting', date: '2026-11-25', end: '2026-11-25', time: '09:00', endTime: '11:00', zone: 'Asia/Jakarta', allDay: false, location: 'Studio Demo', notes: 'Pengambilan gambar utama.' },
  { id: 'review', project: 'a', name: 'Review hasil', date: '2026-11-27', end: '2026-11-27', time: '', endTime: '', zone: 'Asia/Jakarta', allDay: true, location: '', notes: '' },
  { id: 'campaign', project: 'b', name: 'Pengambilan gambar', date: '2026-11-27', end: '2026-11-27', time: '10:00', endTime: '12:00', zone: 'Asia/Jakarta', allDay: false, location: 'Lokasi Demo', notes: 'Jadwal masih tercatat selama project ditunda.' },
  { id: 'papua', project: 'a', name: 'Pengambilan gambar Papua', date: '2026-11-30', end: '2026-11-30', time: '09:00', endTime: '11:00', zone: 'Asia/Jayapura', allDay: false, location: 'Jayapura · Lokasi Demo', notes: 'Jam mengikuti WIT.' },
];

const demoDate = value => new Date(value + 'T12:00:00').toLocaleDateString('id-ID', {
  day: 'numeric', month: 'short', year: 'numeric',
});

function demoSchedule(id) {
  return seedEvents.filter(event => event.project === id).map(event => {
    const zone = { 'Asia/Jakarta': 'WIB', 'Asia/Makassar': 'WITA', 'Asia/Jayapura': 'WIT' }[event.zone];
    const time = event.allDay ? 'Sepanjang hari' :
      `${event.time.replace(':', '.')}–${event.endTime.replace(':', '.')} ${zone}`;
    return { id: event.id, title: event.name, date: event.date, end: event.end, time, when: `${demoDate(event.date)} · ${time}`, location: event.location };
  });
}

function agendaRow({ date, end, title, project, time, location, crew, deadline, delayed, color, notes }, escape, target) {
  const day = new Date(date + 'T12:00:00');
  const month = day.toLocaleDateString('id-ID', { month: 'short' }).toUpperCase();
  const range = end && end !== date ? `${demoDate(date)} – ${demoDate(end)}` : '';
  const tone = deadline ? 'deadline' : color === 'b' ? 'alternate' : 'primary-project';
  const details = [
    [range, 'Tanggal'],
    [time, 'Waktu'],
    [location, 'Lokasi'],
    [crew?.join(', '), 'Kru'],
  ].filter(([value]) => value);
  return `<${target.tag} class="agenda-row ${tone}" ${target.attributes}>
    <time class="agenda-date-chip" datetime="${date}" aria-label="${demoDate(date)}">
      <strong>${day.getDate()}</strong><small>${month}</small>
    </time>
    <span class="agenda-row-body">
      <span class="agenda-row-heading"><strong>${escape(title)}</strong>
        ${deadline || delayed ? `<span class="agenda-tags">
          ${deadline ? '<span class="agenda-tag">Deadline</span>' : ''}
          ${delayed ? '<span class="agenda-tag delayed">Ditunda</span>' : ''}
        </span>` : ''}
      </span>
      <span class="agenda-project">${escape(project)}</span>
      ${details.length ? `<span class="agenda-meta">${details.map(([value, label]) =>
        `<span><span class="agenda-meta-label">${label}</span> ${escape(value)}</span>`).join('')}</span>` : ''}
      ${notes ? `<span class="date-preview-note"><strong>Catatan</strong> ${escape(notes)}</span>` : ''}
    </span>
    <span class="agenda-chevron" aria-hidden="true">›</span>
  </${target.tag}>`;
}

function projectContextMarkup(id) {
  const project = projectContext[id];
  return `<section class="detail-block project-context">
    <h2>Brief project</h2><p>${project.brief}</p>
    <h3>Folder Drive</h3><p class="muted">Folder Drive belum tersedia.</p>
  </section>
  <section class="detail-block project-context">
    <h2>Jadwal project</h2>
    <ul>${demoSchedule(id).map(event => `<li><strong>${event.title}</strong>
      <p class="muted">${event.when}${event.location ? ' · ' + event.location : ''}</p></li>`).join('')}</ul>
    <p>${project.deadline ? 'Deadline · ' + demoDate(project.deadline) : 'Deadline belum ditetapkan.'}</p>
  </section>`;
}
