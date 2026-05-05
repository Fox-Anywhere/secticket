// main.js — SecTicket

// ------------------------------------------------------------------
// 1. TAB SWITCH
// ------------------------------------------------------------------
const TAB_NAMES = ['info', 'desc', 'calls', 'appt', 'files'];

function switchTab(name) {
  document.querySelectorAll('.tabs .tab').forEach((btn, i) => {
    btn.classList.toggle('on', TAB_NAMES[i] === name);
  });
  TAB_NAMES.forEach(n => {
    const panel = document.getElementById('tp-' + n);
    if (panel) panel.classList.toggle('on', n === name);
  });
}

// ------------------------------------------------------------------
// 2. CHIAMATE — righe dinamiche
// ------------------------------------------------------------------
function addCall() {
  const tbody = document.getElementById('call-tbody');
  if (!tbody) return;
  const tr = document.createElement('tr');
  tr.className = 'crow';
  tr.innerHTML =
    '<td><input class="fi fi-time" type="time" name="chiamata_ora[]"></td>' +
    '<td><input class="fi fi-tel" type="tel" name="chiamata_numero[]" placeholder="+39 02..."></td>' +
    '<td><input class="fi fi-name" name="chiamata_nome[]" placeholder="Nome Cognome"></td>' +
    '<td><input class="fi fi-full" name="chiamata_esito[]" placeholder="Esito / Note..."></td>' +
    '<td><button type="button" class="ibtn del" title="Elimina riga">' +
      '<svg width="10" height="10" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 12 12" aria-hidden="true">' +
        '<line x1="2" y1="2" x2="10" y2="10"/><line x1="10" y1="2" x2="2" y2="10"/>' +
      '</svg>' +
    '</button></td>';
  tbody.appendChild(tr);
}

function rmCall(btn) {
  const tbody = document.getElementById('call-tbody');
  if (!tbody) return;
  if (tbody.querySelectorAll('tr').length > 1) {
    btn.closest('tr').remove();
  }
}

// Delega per bottoni X nelle chiamate (cattura anche quelli aggiunti dinamicamente)
const callTbody = document.getElementById('call-tbody');
if (callTbody) {
  callTbody.addEventListener('click', e => {
    const btn = e.target.closest('.del');
    if (btn) rmCall(btn);
  });
}

// ------------------------------------------------------------------
// 3. APPUNTAMENTI — card dinamiche
// ------------------------------------------------------------------
const _PIATTAFORME = ['Teams', 'Zoom', 'Google Meet', 'Webex', 'Telefono', 'In presenza', 'Altro'];
const _PREFISSI = ['+39', '+1', '+44', '+33', '+49', '+34', '+41', '+31', 'Altro'];

function _piattaformaOptions() {
  return _PIATTAFORME.map(p => '<option value="' + p + '">' + p + '</option>').join('');
}

function _prefissoOptions() {
  return _PREFISSI.map(p => '<option value="' + p + '">' + p + '</option>').join('');
}

function togglePiattaformaFields(sel) {
  const row = sel.closest('.appt-row');
  if (!row) return;
  const isTel = sel.value === 'Telefono';
  const linkRow = row.querySelector('.appt-link-row');
  const telRow  = row.querySelector('.appt-tel-row');
  if (linkRow) linkRow.style.display = isTel ? 'none' : '';
  if (telRow)  telRow.style.display  = isTel ? '' : 'none';
}

function addAppt() {
  const list = document.getElementById('appt-list');
  if (!list) return;
  const div = document.createElement('div');
  div.className = 'appt-row';
  div.innerHTML =
    '<div class="fg3">' +
      '<div class="f"><label class="fl">Data</label>' +
        '<input class="fi" type="date" name="appt_data[]"></div>' +
      '<div class="f"><label class="fl">Ora</label>' +
        '<input class="fi" type="time" name="appt_ora[]" value="10:00"></div>' +
      '<div class="f"><label class="fl">Durata (min)</label>' +
        '<input class="fi" type="number" name="appt_durata[]" min="5" step="5" placeholder="30"></div>' +
    '</div>' +
    '<div class="fg">' +
      '<div class="f"><label class="fl">Titolo</label>' +
        '<input class="fi" name="appt_titolo[]" placeholder="Call TAC, Review post-fix..."></div>' +
      '<div class="f"><label class="fl">Piattaforma</label>' +
        '<select class="fs" name="appt_piattaforma[]" onchange="togglePiattaformaFields(this)">' +
          '<option value="">— seleziona —</option>' + _piattaformaOptions() +
        '</select></div>' +
    '</div>' +
    '<div class="f appt-link-row"><label class="fl">Link riunione</label>' +
      '<input class="fi" type="text" name="appt_link[]" placeholder="https://teams.microsoft.com/..."></div>' +
    '<div class="f appt-tel-row" style="display:none"><label class="fl">Numero di telefono</label>' +
      '<div class="fi-link-row">' +
        '<select class="fs" style="width:90px;flex-shrink:0">' +
          _prefissoOptions() +
        '</select>' +
        '<input class="fi" type="tel" name="appt_telefono[]" placeholder="333 123 4567">' +
      '</div></div>' +
    '<div class="f"><label class="fl">Partecipanti / Note pre-meeting</label>' +
      '<textarea class="fta fta-xs" name="appt_note[]"' +
        ' placeholder="Partecipanti, agenda, materiale da preparare..."></textarea></div>' +
    '<div class="appt-row-actions">' +
      '<button type="button" class="ibtn del" title="Rimuovi appuntamento">' +
        '<svg width="10" height="10" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 12 12" aria-hidden="true">' +
          '<line x1="2" y1="2" x2="10" y2="10"/><line x1="10" y1="2" x2="2" y2="10"/>' +
        '</svg>' +
      '</button>' +
    '</div>';
  list.appendChild(div);
}

// Delega per bottoni X negli appuntamenti (cattura anche quelli aggiunti dinamicamente)
const apptList = document.getElementById('appt-list');
if (apptList) {
  apptList.addEventListener('click', e => {
    const btn = e.target.closest('.appt-row-actions .del');
    if (btn) btn.closest('.appt-row').remove();
  });
}

// Inizializza stato campi per appuntamenti già presenti al caricamento pagina
document.querySelectorAll('#appt-list .appt-row select[name="appt_piattaforma[]"]').forEach(sel => {
  togglePiattaformaFields(sel);
});

// ------------------------------------------------------------------
// 4. UPLOAD ALLEGATI via XMLHttpRequest (con progress bar)
// ------------------------------------------------------------------
function _escapeHtml(str) {
  const d = document.createElement('div');
  d.textContent = String(str);
  return d.innerHTML;
}

function _appendAllegato(data) {
  const list = document.getElementById('flist');
  if (!list) return;
  const li = document.createElement('li');
  li.className = 'fitem';
  li.id = 'allegato-' + data.id;
  li.innerHTML =
    '<svg width="10" height="10" fill="none" stroke="var(--text-muted)" stroke-width="1.2" viewBox="0 0 12 12" aria-hidden="true">' +
      '<rect x="2" y="1" width="8" height="10" rx="1"/>' +
      '<line x1="4" y1="4" x2="8" y2="4"/><line x1="4" y1="6.5" x2="8" y2="6.5"/>' +
    '</svg>' +
    '<span class="fn">' + _escapeHtml(data.nome_file) + '</span>' +
    '<span class="fsz">' + _escapeHtml(data.dimensione) + '</span>' +
    '<a class="fdl"' +
      ' href="/download/' + TICKET_ID + '/' + encodeURIComponent(data.nome_file) + '"' +
      ' download="' + _escapeHtml(data.nome_file) + '" title="Scarica">↓</a>' +
    '<button type="button" class="fdel-btn"' +
      ' data-allegato-id="' + data.id + '"' +
      ' data-ticket-id="' + TICKET_ID + '"' +
      ' title="Elimina allegato">' +
      '<svg fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 12 12" aria-hidden="true">' +
        '<line x1="2" y1="2" x2="10" y2="10"/><line x1="10" y1="2" x2="2" y2="10"/>' +
      '</svg>' +
    '</button>';
  list.appendChild(li);
}

function showUploadProgress(filename, pct) {
  const bar = document.getElementById('upload-progress');
  if (!bar) return;
  bar.style.display = 'block';
  bar.querySelector('.up-filename').textContent = filename;
  bar.querySelector('.up-bar-fill').style.width = pct + '%';
  bar.querySelector('.up-pct').textContent = pct + '%';
}

function updateUploadProgress(filename, pct) {
  showUploadProgress(filename, pct);
}

function hideUploadProgress() {
  const bar = document.getElementById('upload-progress');
  if (bar) bar.style.display = 'none';
}

function _uploadFile(file) {
  return new Promise((resolve, reject) => {
    const fd = new FormData();
    fd.append('file', file);
    const xhr = new XMLHttpRequest();

    showUploadProgress(file.name, 0);

    xhr.upload.addEventListener('progress', e => {
      if (e.lengthComputable) {
        updateUploadProgress(file.name, Math.round((e.loaded / e.total) * 100));
      }
    });

    xhr.addEventListener('load', () => {
      hideUploadProgress();
      if (xhr.status === 200) {
        try {
          const data = JSON.parse(xhr.responseText);
          if (data.status === 'ok') {
            _appendAllegato(data);
            resolve(data);
          } else {
            alert('Errore upload: ' + (data.error || 'errore sconosciuto'));
            resolve(null);
          }
        } catch {
          alert('Risposta non valida dal server.');
          resolve(null);
        }
      } else {
        alert('Upload fallito: HTTP ' + xhr.status);
        reject(new Error('Upload fallito: ' + xhr.status));
      }
    });

    xhr.addEventListener('error', () => {
      hideUploadProgress();
      alert('Errore di rete durante l\'upload di ' + file.name + '.');
      reject(new Error('Errore di rete'));
    });

    xhr.open('POST', UPLOAD_URL);
    xhr.send(fd);
  });
}

const fileInput = document.getElementById('file-input');
if (fileInput && typeof TICKET_ID !== 'undefined' && TICKET_ID) {
  fileInput.addEventListener('change', async e => {
    const files = Array.from(e.target.files);
    for (const file of files) {
      await _uploadFile(file);
    }
    e.target.value = '';
  });
}

// Drag & drop sull'upload zone — sequenziale per mostrare progress per ogni file
async function handleDrop(e) {
  e.preventDefault();
  if (typeof TICKET_ID === 'undefined' || !TICKET_ID) return;
  for (const file of Array.from(e.dataTransfer.files)) {
    await _uploadFile(file);
  }
}

// ------------------------------------------------------------------
// 5. ELIMINA ALLEGATO via fetch()
//    Delega su #flist per .fdel-btn (cattura statici + dinamici)
// ------------------------------------------------------------------
async function deleteAllegato(btn) {
  const aid = btn.dataset.allegatoId;
  const tid = btn.dataset.ticketId;
  try {
    const res = await fetch('/ticket/' + tid + '/allegato/' + aid + '/delete',
      { method: 'POST' });
    const data = await res.json();
    if (data.status === 'ok') {
      const li = document.getElementById('allegato-' + aid);
      if (li) li.remove();
    } else {
      alert('Errore durante l\'eliminazione dell\'allegato.');
    }
  } catch {
    alert('Errore di rete durante l\'eliminazione.');
  }
}

const flist = document.getElementById('flist');
if (flist) {
  flist.addEventListener('click', e => {
    const btn = e.target.closest('.fdel-btn');
    if (btn) deleteAllegato(btn);
  });
}

// ------------------------------------------------------------------
// 6. AUTOSAVE — ogni 2 minuti, solo se dirty e ticket esistente
// ------------------------------------------------------------------
const _AUTOSAVE_FIELDS = [
  'titolo', 'cliente', 'stato', 'urgenza', 'vendor', 'ticket_vendor',
  'modello', 'serial_number', 'firmware', 'tags',
  'descrizione', 'logbook', 'prossima_azione'
];

let isDirty = false;

if (typeof TICKET_ID !== 'undefined' && TICKET_ID) {
  const ticketForm = document.getElementById('ticket-form');
  if (ticketForm) {
    ticketForm.addEventListener('input',  () => { isDirty = true; });
    ticketForm.addEventListener('change', () => { isDirty = true; });
  }

  setInterval(async () => {
    if (!isDirty) return;

    const payload = {};
    _AUTOSAVE_FIELDS.forEach(name => {
      const el = document.getElementById(name)
               || document.querySelector('[name="' + name + '"]');
      if (el) payload[name] = el.value;
    });

    const statusEl = document.getElementById('autosave-status');
    try {
      const res = await fetch(DRAFT_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.status === 'ok') {
        isDirty = false;
        if (statusEl) {
          statusEl.innerHTML =
            'Autosalvato alle <span class="save-ok">' + data.draft_at + '</span>';
        }
      } else {
        if (statusEl) {
          statusEl.innerHTML = '<span class="save-err">Errore autosave</span>';
        }
      }
    } catch {
      if (statusEl) {
        statusEl.innerHTML = '<span class="save-err">Errore autosave</span>';
      }
    }
  }, 120000);
}

// ------------------------------------------------------------------
// 7. ARCHIVIO — accordion toggle
// ------------------------------------------------------------------
const archCards = document.getElementById('arch-cards');
if (archCards) {
  archCards.addEventListener('click', e => {
    const hdr = e.target.closest('.ac-hdr');
    if (!hdr) return;
    const ac = hdr.closest('.ac');
    if (!ac) return;
    const body = ac.querySelector('.ac-body');
    const chevron = hdr.querySelector('.ac-chevron');
    if (body) body.classList.toggle('open');
    if (chevron) chevron.classList.toggle('rotated');
  });
}

// ------------------------------------------------------------------
// 8. TEXTAREA AUTO-HEIGHT — grow wrapper (CSS grid + data-value)
// ------------------------------------------------------------------
document.querySelectorAll('.fta-wrap').forEach(wrap => {
  const ta = wrap.querySelector('textarea');
  const sync = () => wrap.setAttribute('data-value', ta.value);
  ta.addEventListener('input', sync);
  sync();
});

// ------------------------------------------------------------------
// 9. ARCHIVIO — ricerca full-text client-side
// ------------------------------------------------------------------
const archivioSearch = document.getElementById('archivio-search');
if (archivioSearch) {
  archivioSearch.addEventListener('input', () => {
    const q = archivioSearch.value.toLowerCase();
    document.querySelectorAll('#arch-cards .ac').forEach(card => {
      card.style.display = !q || card.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });
}

// ------------------------------------------------------------------
// 10. RICERCA GLOBALE
// ------------------------------------------------------------------
const searchInput   = document.getElementById('search-global');
const searchResults = document.getElementById('search-results');

if (searchInput && searchResults) {
  let _searchTimer = null;

  function _urgenzaClass(u) {
    return { 'Critico': 'b-critico', 'Alto': 'b-alto', 'Moderato': 'b-moderato', 'Basso': 'b-basso' }[u] || '';
  }

  function _statoClass(s) {
    return { 'Pendente cliente': 'b-pendcl', 'Pendente vendor': 'b-pendv', 'Monitoraggio': 'b-mon', 'Chiuso': 'b-chiuso' }[s] || '';
  }

  function _renderResults(lista) {
    if (!lista.length) {
      searchResults.innerHTML = '<div class="sr-empty">Nessun risultato</div>';
    } else {
      searchResults.innerHTML = lista.map(t =>
        '<a class="sr-item" href="/ticket/' + t.id + '">' +
          '<span class="sr-num">' + _escapeHtml(t.numero) + '</span>' +
          '<span class="sr-titolo">' + _escapeHtml(t.titolo) + '</span>' +
          '<span class="sr-badges">' +
            '<span class="badge ' + _urgenzaClass(t.urgenza) + '">' + _escapeHtml(t.urgenza) + '</span>' +
            (t.stato === 'Chiuso' ? '<span class="badge b-chiuso">Chiuso</span>' : '') +
          '</span>' +
          (t.cliente ? '<span class="sr-cliente">' + _escapeHtml(t.cliente) + '</span>' : '') +
          (t.estratto ? '<span class="sr-estratto">' + _escapeHtml(t.estratto) + '</span>' : '') +
        '</a>'
      ).join('');
    }
    searchResults.hidden = false;
  }

  function _hideResults() {
    searchResults.hidden = true;
    searchResults.innerHTML = '';
  }

  searchInput.addEventListener('input', () => {
    clearTimeout(_searchTimer);
    const q = searchInput.value.trim();
    if (q.length < 2) { _hideResults(); return; }
    _searchTimer = setTimeout(async () => {
      try {
        const res = await fetch('/api/cerca?q=' + encodeURIComponent(q));
        const data = await res.json();
        _renderResults(data.risultati);
      } catch { _hideResults(); }
    }, 300);
  });

  searchInput.addEventListener('keydown', e => {
    if (e.key === 'Escape') { _hideResults(); searchInput.blur(); }
  });

  document.addEventListener('click', e => {
    if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
      _hideResults();
    }
  });
}

// ------------------------------------------------------------------
// 11. NOTIFICHE BROWSER — avviso appuntamenti entro 30 minuti
// ------------------------------------------------------------------
const _notificheFired = new Set();
let _notifInterval = null;

async function checkNotifiche() {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  try {
    const res = await fetch('/api/prossimi-appuntamenti');
    const data = await res.json();
    for (const a of data.appuntamenti) {
      const key = a.id + '@' + a.ora;
      if (_notificheFired.has(key)) continue;
      _notificheFired.add(key);
      const heading = 'Appuntamento tra ' + a.minuti_mancanti + ' min · ' + a.ora;
      const body = (a.titolo || '—') +
        (a.ticket_numero ? '\n' + a.ticket_numero : '') +
        (a.ticket_cliente ? ' · ' + a.ticket_cliente : '');
      new Notification(heading, { body, tag: 'appt-' + a.id });
    }
  } catch { /* ignora errori di rete */ }
}

function _avviaNotifiche() {
  if (_notifInterval) return;
  checkNotifiche();
  _notifInterval = setInterval(checkNotifiche, 60000);
}

function _aggiornaBottoneNotifiche() {
  const btn = document.getElementById('notif-btn');
  if (!btn) return;
  if (!('Notification' in window)) { btn.style.display = 'none'; return; }
  if (Notification.permission === 'granted') {
    btn.classList.add('on');
    btn.title = 'Notifiche attive';
  } else if (Notification.permission === 'denied') {
    btn.style.opacity = '.4';
    btn.title = 'Notifiche bloccate — sblocca dal browser';
  }
}

async function richiestaNotifiche() {
  if (!('Notification' in window)) return;
  if (Notification.permission === 'default') {
    await Notification.requestPermission();
  }
  _aggiornaBottoneNotifiche();
  if (Notification.permission === 'granted') {
    _avviaNotifiche();
  }
}

// Inizializzazione al caricamento: aggiorna bottone e avvia polling se già autorizzato
_aggiornaBottoneNotifiche();
if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
  _avviaNotifiche();
}
