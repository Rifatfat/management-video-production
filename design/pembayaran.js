// Data fiktif berada di memori prototype dan direset saat halaman dimuat ulang.
const $ = (selector) => document.querySelector(selector);
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const rupiah = (value) => 'Rp' + value.toLocaleString('id-ID');
const dateLabel = (value) => value ? new Date(value + 'T12:00:00').toLocaleDateString('id-ID',{day:'numeric',month:'short',year:'numeric'}) : '—';
function freshProjects() {
  return demoProjects.map(project => ({ ...structuredClone(project), started: project.status === 'Berjalan' }));
}
let projects = freshProjects();
let role = new URLSearchParams(location.search).get('role') === 'worker' ? 'worker' : 'admin';
const screen = new URLSearchParams(location.search).get('screen');
let view = role === 'worker' ? (screen === 'Beranda' ? 'Beranda' : 'Riwayat') : (['Beranda','Rekap'].includes(screen) ? screen : 'Project');
const requestedProject = new URLSearchParams(location.search).get('project');
let selected = projects.some(project => project.id === requestedProject) ? requestedProject : null;
let listTab = ['unpaid', 'archive'].includes(screen) && role === 'admin' ? screen : 'active';
let filters = {period:'2026-11',worker:'',status:'',payment:'',archive:'all'};
let currentAction = null;
let printSnapshot = '';
let toastTimer;
const payable = (a) => a.fee > 0;
const paymentLabel = (a) => !payable(a) ? 'Tanpa bayaran' : a.paid ? 'Sudah dibayar' : 'Belum dibayar';
function assignments(project) { return project.assignments.filter((a) => role === 'admin' || a.name === 'Budi'); }
function total(rows) { return rows.reduce((s,{a}) => ({fee:s.fee+a.fee,paid:s.paid+(a.paid?a.fee:0),unpaid:s.unpaid+(!a.paid?a.fee:0)}),{fee:0,paid:0,unpaid:0}); }
function allRows() { return projects.flatMap((p) => assignments(p).map((a) => ({p,a}))); }
function toast(value) { clearTimeout(toastTimer);$('#toast').textContent=value;$('#toast').classList.add('visible');toastTimer=setTimeout(()=>$('#toast').classList.remove('visible'),3500); }
function summary(rows) {
  const totals = total(rows);
  return `<div class="summary-grid">
    <div class="summary"><p>Total fee</p><strong>${summaryCount(totals.fee, 'Rp')}</strong></div>
    <div class="summary paid"><p>Sudah dibayar</p><strong>${summaryCount(totals.paid, 'Rp')}</strong></div>
    <div class="summary unpaid"><p>Belum dibayar</p><strong>${summaryCount(totals.unpaid, 'Rp')}</strong></div>
  </div>`;
}
function nav() {
  const names=role==='admin'?['Beranda','Project','Kalender','Pekerja','Rekap']:['Beranda','Kalender','Riwayat'];
  paintNavigation($('#desktop-nav'), names, view);
  paintNavigation($('#mobile-nav'), role==='admin'?['Beranda','Project','Kalender','Lainnya']:names, view==='Rekap'?'Lainnya':view);
}
function heading(title,description) { return `<header class="finance-header"><div><p class="eyebrow">${esc(description)}</p><h1 tabindex="-1">${esc(title)}</h1></div></header>`; }
function render() {
  nav();document.title=`${view} — Management Video Production`;
  if(selected){renderProject();return;}
  if(view==='Rekap'&&role==='admin'){renderReport();return;}
  if(view==='Beranda'){renderHome();return;}
  renderList();
}
function renderHome() {
  const admin = role === 'admin';
  const visible = projects.map(project => ({ ...project, assignments: assignments(project) }));
  $('#main').innerHTML = dashboardMarkup({
    projects: admin ? visible : visible.filter(project => project.assignments.length),
    worker: admin ? null : 'Budi',
    escape: esc,
    account: '<button class="mobile-account" data-nav="Akun">Akun</button>',
    action(target, label, style = '') {
      const route = { Arsip: 'data-tab="archive"', Tunggakan: 'data-tab="unpaid"', 'Buat project': 'data-create-project' };
      return `<button class="${style}" ${route[target] ?? `data-nav="${target}"`}>${label}</button>`;
    },
    open: (project, label, name, assignee = '') => `<button data-project="${project.id}" data-assignee="${esc(assignee)}" aria-label="${esc(name)}">${label}</button>`,
  });
}
function renderList() {
  const all=allRows();
  const visible=projects.filter(p=>assignments(p).length).filter(p=>role==='worker'||(listTab==='unpaid'?p.assignments.some(a=>payable(a)&&!a.paid):p.archived===(listTab==='archive')));
  $('#main').innerHTML=heading(role==='worker'?'Riwayat saya':view==='Beranda'?'Beranda':'Project',role==='worker'?'Budi · Riwayat dan fee pribadi':'Project dan catatan pembayaran')+`<p class="subtle-label">${role==='worker'?'Fee saya':'Semua project'} · Termasuk arsip</p>`+summary(all)+`${role==='admin'?'<div class="section-bar"><div class="segmented"><button data-tab="active" aria-pressed="'+(listTab==='active')+'">Aktif</button><button data-tab="archive" aria-pressed="'+(listTab==='archive')+'">Arsip</button></div><button data-tab="unpaid">Lihat belum dibayar</button></div>':''}<h2>${role==='worker'?'Project saya':listTab==='unpaid'?'Belum dibayar · Termasuk arsip':listTab==='archive'?'Arsip project':'Project aktif'}</h2><div class="project-list" style="margin-top:16px">${visible.map(p=>`<article class="project-card"><div class="card-head"><div><h2>${esc(p.name)}</h2><p>${esc(p.client)} · Masuk ${dateLabel(p.entered)}</p></div><span class="status-label">${p.status}${p.archived?' · Arsip':''}</span></div>${role==='worker'?`<p style="margin-top:16px">${rupiah(assignments(p)[0].fee)} · ${paymentLabel(assignments(p)[0])}</p>`:''}<div class="actions"><button class="primary" data-project="${p.id}">Buka ${esc(p.name)}</button></div></article>`).join('')||'<div class="empty-state">Belum ada project pada daftar ini.</div>'}</div>`;
}
function renderProject() {
  const p=projects.find(p=>p.id===selected);
  if(!p||!assignments(p).length){selected=null;render();return;}
  const admin = role === 'admin';
  const deadline = projectContext[p.id].deadline;
  $('#main').innerHTML = `<button data-back>${view === 'Beranda' ? '‹ Kembali ke beranda' : '‹ Kembali ke daftar'}</button>` +
    heading(p.name, `${p.client} · ${p.status}${p.archived ? ' · Arsip' : ''}`) +
    `<div class="project-info"><span>Tanggal masuk ${dateLabel(p.entered)}</span>${deadline ? `<span>Deadline ${dateLabel(deadline)}</span>` : ''}</div>` +
    (admin ? `<div class="actions"><button data-status="${p.id}">Ubah status pekerjaan</button>
      <button data-archive="${p.id}">${p.archived ? 'Pulihkan project' : 'Arsipkan project'}</button>
      <button data-history="${p.id}">Riwayat perubahan</button></div>` + summary(assignments(p).map(a => ({p,a}))) : '') +
    `<div class="section-bar"><h2>${admin ? 'Tim & pembayaran' : 'Fee saya'}</h2>
      ${admin && p.status !== 'Selesai' ? '<button data-add-worker>Tambah pekerja</button>' : ''}</div>
    ${admin ? assignmentHint(p) : ''}
    <div class="assignment-list">${assignments(p).map(a => assignmentCard(p, a, admin)).join('')}</div>` +
    (!admin ? projectContextMarkup(p.id) + `<section class="detail-block"><h2>Tim project</h2>
      ${p.assignments.map(a => `<p>${esc(a.name)} · ${esc(a.roles)}</p>`).join('')}</section>` : '');
}

function canReplace(p, a) {
  return !p.started && p.status === 'Belum mulai' && !a.paymentRecorded && !a.paid;
}

function assignmentHint(p) {
  const notes = [];
  if (p.started) notes.push('Project pernah berjalan. Pekerja yang sudah ditugaskan tetap tercatat.');
  else if (p.status !== 'Belum mulai') notes.push('Koreksi pekerja tersedia saat status Belum mulai dan project belum pernah berjalan.');
  else if (p.assignments.some(a => a.paymentRecorded || a.paid)) notes.push('Selesaikan koreksi catatan pembayaran sebelum mengoreksi pekerja terkait.');
  if (p.status === 'Selesai') notes.push('Buka kembali project ke status Berjalan untuk menambah pekerja.');
  return notes.length ? `<p class="assignment-hint muted">${notes.join(' ')}</p>` : '';
}

function assignmentCard(p, a, admin) {
  const statusClass = a.fee === 0 ? 'subtle-label' : a.paid ? 'status-paid' : 'status-unpaid';
  return `<article class="assignment-card" tabindex="-1" data-assignment="${esc(a.name)}"><div class="card-head"><div><h3>${esc(a.name)}</h3>
    <p>${esc(a.roles)}</p></div><span class="${statusClass}">${paymentLabel(a)}</span></div>
    <p class="amount">${rupiah(a.fee)}</p>
    ${a.paid ? `<p class="subtle-label">Dibayar ${dateLabel(a.date)}${admin ? ' · ' + esc(a.method) : ''}</p>` : ''}
    ${admin ? `<div class="actions">
      ${a.fee > 0 && !a.paid ? `<button class="primary" data-pay="${esc(a.name)}">Tandai sudah dibayar</button>` : ''}
      <button data-correct="${esc(a.name)}">Koreksi ${a.paid ? 'pembayaran' : 'fee'}</button>
      <button data-add-role="${esc(a.name)}">Tambah peran</button>
      ${canReplace(p, a) ? `<button data-replace-worker="${esc(a.name)}">Koreksi pekerja</button>` : ''}
    </div>` : ''}</article>`;
}
function focusProject(assignee) {
  const card = [...document.querySelectorAll('[data-assignment]')].find(item => item.dataset.assignment === assignee);
  if (card) {
    card.focus({ preventScroll: true });
    card.scrollIntoView({ block: 'start' });
  } else $('#main h1').focus();
}
function openDialog(title,body){$('#action-content').innerHTML=`<div class="dialog-heading"><h2 id="action-title">${esc(title)}</h2><button class="square" data-close aria-label="Tutup">×</button></div>${body}`;if(!$('#action-dialog').open)$('#action-dialog').showModal();}
function log(p,description,reason='') { p.history.unshift({at:new Date().toISOString(),by:'Admin Demo',description,reason}); }
const demoWorkers = ['Budi', 'Citra', 'Dina'];

function assignmentForm(kind, name) {
  const project = projects.find(p => p.id === selected);
  if (role !== 'admin' || !project) return;
  const worker = project.assignments.find(a => a.name === name);
  if (kind === 'replace' && (!worker || !canReplace(project, worker))) return;
  if (kind === 'add' && project.status === 'Selesai') return;
  if (kind === 'role' && !worker) return;
  const candidates = demoWorkers.filter(person => !project.assignments.some(a => a.name === person));
  const title = { add: 'Tambah pekerja', replace: 'Koreksi pekerja', role: 'Tambah peran' }[kind];
  if (kind !== 'role' && !candidates.length) {
    openDialog(title, '<p>Semua pekerja contoh sudah ditugaskan.</p>');
    return;
  }
  openDialog(title, `<p>${esc(project.name)}${worker ? ' · ' + esc(worker.name) : ''}</p>
    <form id="assignment-form" data-kind="${kind}" data-worker="${esc(name)}">
      ${kind !== 'role' ? `<label for="assignment-worker">Pekerja</label><select id="assignment-worker" name="worker" required>
        <option value="">Pilih pekerja</option>${candidates.map(person => `<option>${person}</option>`).join('')}</select>` : ''}
      ${kind !== 'replace' ? '<label for="assignment-role">Peran</label><input id="assignment-role" name="assignment-role" maxlength="50" required>' : ''}
      ${kind === 'add' ? '<label for="assignment-fee">Total fee (Rp)</label><input id="assignment-fee" name="fee" type="number" min="0" step="1" required>' : ''}
      ${kind === 'role' ? `<p class="form-help">Fee penugasan tetap ${rupiah(worker.fee)}.</p>` : ''}
      ${kind === 'replace' ? '<p class="form-help">Pekerja pengganti menerima peran dan fee pada penugasan ini.</p>' : ''}
      <p class="field-error" role="alert" id="assignment-error"></p>
      <footer class="dialog-footer"><button type="button" data-close>Batal</button><button class="primary">Simpan penugasan</button></footer>
    </form>`);
}

function saveAssignment(form) {
  if (role !== 'admin') return;
  const project = projects.find(p => p.id === selected);
  if (!project) return;
  const data = new FormData(form);
  const kind = form.dataset.kind;
  const worker = project.assignments.find(a => a.name === form.dataset.worker);
  const name = data.get('worker');
  const job = data.get('assignment-role')?.trim();
  const fee = Number(data.get('fee'));
  if (kind !== 'role' && (!demoWorkers.includes(name) || project.assignments.some(a => a.name === name))) return;
  if (kind === 'role' && worker) {
    const roles = worker.roles.split(' · ');
    if (!job || roles.some(value => value.toLowerCase() === job.toLowerCase())) {
      $('#assignment-error').textContent = 'Masukkan peran yang belum dimiliki pekerja ini.';
      return;
    }
    worker.roles = [...roles, job].join(' · ');
    log(project, `${worker.name} · Peran ditambah: ${job}`);
  } else if (kind === 'replace' && worker && canReplace(project, worker)) {
    log(project, `Pekerja dikoreksi: ${worker.name} → ${name}`);
    worker.name = name;
  } else if (kind === 'add' && project.status !== 'Selesai') {
    if (!job || !Number.isSafeInteger(fee) || fee < 0) {
      $('#assignment-error').textContent = 'Isi peran dan total fee yang valid.';
      return;
    }
    project.assignments.push({ name, roles: job, fee, paid: false, date: '', method: '', note: '' });
    log(project, `Pekerja ditambahkan: ${name} · ${job} · ${rupiah(fee)}`);
  } else return;
  $('#action-dialog').close();
  render();
  toast('Penugasan tersimpan di prototype.');
}
function describePayment(a) { return `${rupiah(a.fee)} / ${paymentLabel(a)}${a.paid?' / '+dateLabel(a.date)+' / '+a.method:''}${a.note?' / Keterangan '+a.note:''}`; }
function payForm(name,correction){
  if(role!=='admin')return;
  const p=projects.find(p=>p.id===selected),a=p.assignments.find(a=>a.name===name);
  if(!a||(!correction&&(a.paid||!payable(a))))return;
  currentAction={project:p.id,name,correction,before:structuredClone(a)};
  openDialog(correction?'Koreksi catatan':'Catat pembayaran',`<p class="subtle-label">${esc(p.name)} · ${esc(a.name)}</p><div class="detail-block"><p>${esc(a.roles)}</p><h2>${rupiah(a.fee)}</h2><p>${paymentLabel(a)}${a.paid?' · '+dateLabel(a.date):''}</p></div><form id="payment-form"><div id="payment-error" class="alert error" role="alert" hidden></div>${correction?`<label for="fee">Fee setelah koreksi</label><input id="fee" name="fee" type="number" min="0" step="1" value="${a.fee}" required><label for="paid-state">Status pembayaran setelah koreksi</label><select id="paid-state" name="paid"><option value="unpaid" ${!a.paid?'selected':''}>Belum dibayar</option><option value="paid" ${a.paid?'selected':''}>Sudah dibayar</option></select><p class="form-help" id="zero-help" hidden>Fee Rp0 akan berlabel Tanpa bayaran.</p>`:''}<div id="paid-fields"><label for="paid-date">Tanggal bayar *</label><input id="paid-date" name="date" type="date" value="${a.date}" required><label for="method">Metode pembayaran *</label><select id="method" name="method" required><option value="">Pilih metode</option>${['Transfer bank','Tunai','Dompet digital','Lainnya'].map(m=>`<option ${a.method===m?'selected':''}>${m}</option>`).join('')}</select></div><label for="payment-note">Keterangan (opsional)</label><textarea id="payment-note" name="note">${esc(a.note)}</textarea>${correction?'<label for="reason">Alasan koreksi *</label><textarea id="reason" name="reason" required></textarea>':''}<footer class="dialog-footer"><button type="button" data-close>Batal</button><button class="primary" type="submit">Tinjau catatan</button></footer></form>`);
  if(correction)updatePaidFields();
}
function updatePaidFields(){const zero=Number($('#fee').value)===0;const paid=$('#paid-state').value==='paid'&&!zero;$('#zero-help').hidden=!zero;$('#paid-state').disabled=zero;$('#paid-fields').hidden=!paid;$('#paid-date').required=paid;$('#method').required=paid;}
function reviewPayment(form){
  const action=currentAction;if(role!=='admin'||!action)return;
  const data=new FormData(form),fee=action.correction?Number(data.get('fee')):action.before.fee;
  const paid=fee>0&&(!action.correction||data.get('paid')==='paid');
  const reason=String(data.get('reason')||'').trim();
  if(!Number.isSafeInteger(fee)||fee<0||(paid&&(!data.get('date')||!data.get('method')))||(action.correction&&!reason)){$('#payment-error').hidden=false;$('#payment-error').textContent='Periksa fee, tanggal bayar, metode, dan alasan yang diperlukan.';return;}
  action.after={...action.before,fee,paid,date:paid?data.get('date'):'',method:paid?data.get('method'):'',note:String(data.get('note')||'').trim()};action.reason=reason;
  openDialog('Tinjau catatan',`<p>${esc(action.name)}</p><dl class="detail-block"><dt>Sebelumnya</dt><dd>${rupiah(action.before.fee)} · ${paymentLabel(action.before)}</dd><dt>Setelah disimpan</dt><dd>${rupiah(fee)} · ${paymentLabel(action.after)}${paid?' · '+dateLabel(action.after.date):''}</dd>${paid?`<dt>Metode</dt><dd>${esc(action.after.method)}</dd>`:''}${reason?`<dt>Alasan</dt><dd>${esc(reason)}</dd>`:''}</dl>${action.before.paid&&action.correction&&paid?'<p class="alert warning">Dengan menyimpan, admin mengonfirmasi status sudah dibayar tetap benar untuk fee setelah koreksi.</p>':''}<footer class="dialog-footer"><button data-edit-payment>Kembali</button><button class="primary" id="commit-payment">Simpan catatan</button></footer>`);
}
function commitPayment(){
  const action=currentAction;if(!action||role!=='admin')return;
  const p=projects.find(p=>p.id===action.project),index=p.assignments.findIndex(a=>a.name===action.name);
  if(JSON.stringify(p.assignments[index])!==JSON.stringify(action.before)){openDialog('Data telah berubah','<p>Muat ulang detail project sebelum mencatat perubahan.</p><button data-close>Kembali ke project</button>');currentAction=null;return;}
  p.assignments[index]={...action.after, paymentRecorded: action.before.paymentRecorded || action.before.paid || action.after.paid};
  log(p,`${action.name} · ${describePayment(action.before)} → ${describePayment(action.after)}`,action.reason);
  currentAction=null;$('#action-dialog').close();render();toast('Catatan pembayaran tersimpan di prototype.');
}
function archiveDialog(id){const p=projects.find(p=>p.id===id);openDialog(p.archived?'Pulihkan project':'Arsipkan project',`<p>${esc(p.name)}</p><p class="form-help">${p.archived?'Project akan tampil kembali di daftar aktif.':'Project tetap tersedia di rekap dan riwayat pekerja.'}</p>${!p.archived&&(p.status!=='Selesai'||p.assignments.some(a=>payable(a)&&!a.paid))?'<p class="alert warning">Project masih memiliki pekerjaan atau fee belum dibayar yang perlu ditindaklanjuti. Pembayaran tetap dapat dicatat dari arsip.</p>':''}<footer class="dialog-footer"><button data-close>Batal</button><button class="primary" data-confirm-archive="${p.id}">${p.archived?'Pulihkan':'Arsipkan'}</button></footer>`);}
function filteredRows(){return allRows().filter(({p,a})=>(!filters.period||p.entered.startsWith(filters.period))&&(!filters.worker||a.name===filters.worker)&&(!filters.status||p.status===filters.status)&&(!filters.payment||paymentLabel(a)===filters.payment)&&(filters.archive==='all'||p.archived===(filters.archive==='archived')));}
function scopeLabel(){return `Tanggal masuk ${filters.period||'semua periode'} · ${filters.worker||'Semua pekerja'} · ${filters.status||'Semua status pekerjaan'} · ${filters.payment||'Semua pembayaran'} · ${filters.archive==='all'?'Termasuk arsip':filters.archive==='archived'?'Hanya arsip':'Hanya aktif'}`;}
function rowsTable(rows){return `<table class="data-table"><thead><tr><th>Project / klien</th><th>Tanggal masuk / pekerjaan</th><th>Pekerja / peran</th><th>Fee</th><th>Pembayaran</th></tr></thead><tbody>${rows.map(({p,a})=>`<tr><td data-label="Project / klien">${esc(p.name)}${p.archived?' · Arsip':''}<small>${esc(p.client)}</small></td><td data-label="Tanggal masuk / pekerjaan">${dateLabel(p.entered)}<small>${p.status}</small></td><td data-label="Pekerja / peran">${esc(a.name)}<small>${esc(a.roles)}</small></td><td class="money" data-label="Fee">${rupiah(a.fee)}</td><td data-label="Pembayaran">${paymentLabel(a)}<small>${a.paid?dateLabel(a.date):'—'}</small></td></tr>`).join('')}</tbody></table>`;}
function selectFilter(name,label,options){return `<div><label for="filter-${name}">${label}</label><select id="filter-${name}" data-filter="${name}">${options.map(([value,text])=>`<option value="${value}" ${filters[name]===value?'selected':''}>${text}</option>`).join('')}</select></div>`;}
function renderReport(){
  const rows=filteredRows(),count=new Set(rows.map(r=>r.p.id)).size;
  $('#main').innerHTML=heading('Rekap','Berdasarkan tanggal project masuk')+`<div class="filters"><div><label for="filter-period">Bulan masuk</label><input type="month" id="filter-period" data-filter="period" value="${filters.period}"></div>`+selectFilter('worker','Pekerja',[['','Semua pekerja'],...demoWorkers.map(name=>[name,name])])+selectFilter('status','Status pekerjaan',[['','Semua status'],...['Belum mulai','Berjalan','Ditunda','Selesai'].map(s=>[s,s])])+selectFilter('payment','Pembayaran',[['','Semua pembayaran'],...['Belum dibayar','Sudah dibayar','Tanpa bayaran'].map(s=>[s,s])])+selectFilter('archive','Cakupan arsip',[['all','Termasuk arsip'],['active','Hanya aktif'],['archived','Hanya arsip']])+`</div><p class="form-help">${scopeLabel()}</p>`+summary(rows)+`<div class="section-bar"><h2>${count} project${filters.worker?' yang melibatkan '+filters.worker:''}</h2><button class="primary" id="preview-report">Preview PDF</button></div><div class="report-card table-wrap">${rows.length?rowsTable(rows):'<p class="muted">Belum ada hasil untuk filter ini.</p>'}</div>`;
}
function previewReport(){
  if(role!=='admin')return;
  const rows=filteredRows(),s=total(rows),printed=new Date().toLocaleString('id-ID',{timeZone:'Asia/Jakarta'});
  printSnapshot=`<h1>Rekap Management Video Production</h1><p>${esc(scopeLabel())}</p><p>Dicetak ${printed} WIB · Status pembayaran terkini</p><p>${new Set(rows.map(r=>r.p.id)).size} project${filters.worker?' yang melibatkan '+esc(filters.worker):''}</p>${rowsTable(rows)}<p>Total fee ${rupiah(s.fee)} · Sudah dibayar ${rupiah(s.paid)} · Belum dibayar ${rupiah(s.unpaid)}</p>`;
  openDialog('Preview PDF',`<div class="report-preview"><div class="table-wrap">${printSnapshot}</div></div><footer class="dialog-footer"><button data-close>Kembali</button><button id="print-pdf" class="primary">Cetak / Simpan PDF</button></footer>`);
}
document.addEventListener('click',event=>{
  const b=event.target.closest('button');if(!b)return;
  if(b.hasAttribute('data-close'))$('#action-dialog').close();
  if(b.hasAttribute('data-back')) swapPage(() => {
    selected = null;
    render();
    $('#main h1').focus();
  });
  if(b.hasAttribute('data-create-project') && role === 'admin') openDialog('Buat project', createProjectLinks);
  if(b.dataset.nav){
    if(b.dataset.nav==='Kalender'){location.href='prototype-kalender.html?role='+role+'&dari='+view;return;}
    if(b.dataset.nav==='Lainnya'){openDialog('Lainnya','<div class="assignment-list"><button data-nav="Pekerja">Pekerja</button><button data-nav="Rekap">Rekap</button><button data-nav="Akun">Akun</button></div>');return;}
    if(b.dataset.nav==='Pekerja'||b.dataset.nav==='Akun'){location.href='prototype-akun.html?layar='+b.dataset.nav+(role==='worker'?'&contoh=Budi':'');return;}
    $('#action-dialog').close();
    if (view === b.dataset.nav && !selected && (view !== 'Project' || listTab === 'active')) return;
    swapPage(() => {
      view = b.dataset.nav;
      selected = null;
      if (view === 'Project') listTab = 'active';
      render();
    });
  }
  if(b.dataset.tab) {
    const openProjectList = () => {
      view = 'Project';
      listTab = b.dataset.tab;
      selected = null;
      render();
      $('#main h1').focus();
    };
    if (view === 'Project' && listTab === b.dataset.tab) openProjectList();
    else swapPage(openProjectList);
  }
  if(b.dataset.project) swapPage(() => {
    selected = b.dataset.project;
    render();
    focusProject(b.dataset.assignee);
  });
  if(b.dataset.pay)payForm(b.dataset.pay,false);
  if(b.dataset.correct)payForm(b.dataset.correct,true);
  if(b.hasAttribute('data-add-worker'))assignmentForm('add','');
  if(b.dataset.addRole)assignmentForm('role',b.dataset.addRole);
  if(b.dataset.replaceWorker)assignmentForm('replace',b.dataset.replaceWorker);
  if(b.id==='commit-payment')commitPayment();
  if(b.hasAttribute('data-edit-payment')&&currentAction){
    const draft=currentAction;payForm(draft.name,draft.correction);
    if(draft.correction){$('#fee').value=draft.after.fee;$('#paid-state').value=draft.after.paid?'paid':'unpaid';$('#reason').value=draft.reason;updatePaidFields();}
    $('#paid-date').value=draft.after.date;$('#method').value=draft.after.method;$('#payment-note').value=draft.after.note;currentAction=draft;
  }
  if(b.dataset.archive&&role==='admin')archiveDialog(b.dataset.archive);
  if(b.dataset.confirmArchive&&role==='admin'){const p=projects.find(p=>p.id===b.dataset.confirmArchive);p.archived=!p.archived;log(p,p.archived?'Project diarsipkan':'Project dipulihkan');$('#action-dialog').close();render();}
  if(b.dataset.status&&role==='admin'){const p=projects.find(p=>p.id===b.dataset.status);openDialog('Status pekerjaan',`<form id="status-form"><label for="work-status">Status ${esc(p.name)}</label><select id="work-status">${['Belum mulai','Berjalan','Ditunda','Selesai'].map(s=>`<option ${p.status===s?'selected':''}>${s}</option>`).join('')}</select><p class="form-help">Status pembayaran tetap tercatat per pekerja.</p><footer class="dialog-footer"><button type="button" data-close>Batal</button><button class="primary">Simpan status</button></footer></form>`);}
  if(b.dataset.history&&role==='admin'){const p=projects.find(p=>p.id===b.dataset.history);openDialog('Riwayat perubahan',p.history.map(h=>`<div class="audit-entry"><small>${esc(h.by)} · ${new Date(h.at).toLocaleString('id-ID',{timeZone:'Asia/Jakarta'})} WIB</small><p>${esc(h.description)}</p>${h.reason?`<p>Alasan ${esc(h.reason)}</p>`:''}</div>`).join('')||'<p>Belum ada perubahan dalam sesi demo ini.</p>');}
  if(b.id==='preview-report')previewReport();
  if(b.id==='print-pdf'&&role==='admin'){$('#print-report').innerHTML=printSnapshot;window.print();}
});
document.addEventListener('submit',event=>{
  if(event.target.id==='payment-form'){event.preventDefault();reviewPayment(event.target);}
  if(event.target.id==='status-form'){event.preventDefault();if(role!=='admin')return;const p=projects.find(p=>p.id===selected);log(p,`Status pekerjaan ${p.status} → ${$('#work-status').value}`);p.status=$('#work-status').value;p.started ||= ['Berjalan','Selesai'].includes(p.status);$('#action-dialog').close();render();}
  if(event.target.id==='assignment-form'){event.preventDefault();saveAssignment(event.target);}
});
document.addEventListener('change',event=>{
  if(event.target.dataset.filter){filters[event.target.dataset.filter]=event.target.value;renderReport();}
  if(['fee','paid-state'].includes(event.target.id))updatePaidFields();
});
$('#role').addEventListener('change',event=>{role=event.target.value;selected=null;currentAction=null;printSnapshot='';$('#print-report').innerHTML='';$('#action-dialog').close();if(view!=='Beranda') view=role==='admin'?'Project':'Riwayat';render();});
$('#reset').addEventListener('click',()=>{projects=freshProjects();selected=null;currentAction=null;listTab='active';$('#action-dialog').close();render();toast('Data contoh dikembalikan ke awal.');});
$('#role').value=role;
render();
animateSummary();
if (selected) focusProject(new URLSearchParams(location.search).get('pekerja'));
