# Ticketing Portal — Contesto progetto

## ⚠️ Design system — NON MODIFICARE MAI QUESTA SEZIONE
- Tema: dark, ispirato a GitHub dark mode
- Tutti i colori sono in `styles/tokens.css` come variabili CSS
- Non usare mai colori hardcoded — solo `var(--nome-variabile)`
- Font stack: system-ui, -apple-system, sans-serif
- Font mono (per numeri ticket, SN, TAC): ui-monospace, 'Cascadia Code', monospace

## ⚠️ Regole per Claude Code — NON MODIFICARE MAI QUESTA SEZIONE
- Alla fine di ogni sessione con modifiche significative, aggiorna le sezioni
  "Stato progetto", "Funzionalità implementate", "Bug aperti" e aggiungi
  una voce in "Sessioni" con data, modifiche, bug risolti, prossimi step.
- NON modificare mai le sezioni con prefisso ⚠️.
- NON usare mai colori hardcoded — solo variabili CSS da tokens.css.

## Descrizione progetto
Ticketing Portal interno per gestione ticket IT/MSP.
Uso personale. Stack: Flask, SQLAlchemy, SQLite.

## Stato progetto
App completa e funzionante. Tutte le viste principali implementate. DB SQLite con
migrazione automatica al boot per nuove colonne (`presa_in_carico`). Nessun blocco
critico noto. Avvio: `python app.py` → http://localhost:5000

File principali:
- `models.py` — ORM (Ticket, Chiamata, Appuntamento, Allegato)
- `app.py` — Flask factory, 11 route, context processor, migrazione DB
- `static/css/main.css` — tutti gli stili, solo `var()` da tokens.css
- `static/js/main.js` — vanilla JS, 8 sezioni
- `templates/` — base.html, dashboard.html, ticket.html, archive.html, appointments.html

## Funzionalità implementate

**Dashboard** (`/`)
- Lista ticket attivi ordinati per urgenza (Critico→Basso) poi `last_updated` ASC
- Filtri per stato (Pendente cliente/vendor, Monitoraggio) e urgenza (Critico, Alto)
- Metriche: critici aperti, pend. vendor, monitoraggio, prossimo appuntamento
- Card con stale alert (ambra) se nessun aggiornamento oltre soglia urgenza
- Footer card: contatori (chiamate · allegati · logbook) + presa in carico

**Ticket** (`/ticket/<id>`, `/ticket/nuovo`)
- 5 tab sempre nel DOM: Info, Descrizione, Chiamate, Appuntamenti, Allegati
- Tab Allegati fuori dal `<form>` principale (upload separato via XHR)
- Autosave ogni 2 minuti via fetch() JSON su `/ticket/<id>/draft`
  (aggiorna solo `draft_at`, mai `last_updated`)
- `last_updated` aggiornato SOLO su salvataggio manuale (`POST /ticket/salva`)
- Pill informativi nell'intestazione: ultimo aggiornamento + presa in carico
- Campo "Presa in carico" (data + ora) con fallback su `created_at`
- Chiusura ticket → redirect archivio; eliminazione ticket → cancella file + db

**Archivio** (`/archivio`)
- Solo ticket con `stato == 'Chiuso'`, ordinati per `last_updated DESC`
- Accordion espandibile con chevron animato
- Griglia dati: apparato, presa in carico, ticket vendor, ultimo aggiornamento,
  descrizione, logbook, chiamate, allegati scaricabili, appuntamenti, tag
- Ricerca full-text client-side su tutto il testo della card

**Appuntamenti** (`/appuntamenti`)
- 3 sezioni: Oggi (bordo blu), Prossimi (bordo verde), Passati (opacity ridotta)
- Card con badge urgenza del ticket collegato, link diretto al ticket, piattaforma,
  link riunione cliccabile, note partecipanti
- Sezioni vuote non renderizzate

**Upload allegati**
- XMLHttpRequest con progress bar visiva (`#upload-progress`, `.up-bar-fill`)
- Drag & drop + click, elaborazione sequenziale per file multipli
- Download diretto, eliminazione con rimozione file fisico
- Nessun limite di dimensione (rimosso `MAX_CONTENT_LENGTH`)
- File salvati in `uploads/<ticket_id>/<filename>`

**Modello dati**
- `Ticket`: 20 colonne, 3 relazioni cascade delete-orphan, 7 property computate
- `Chiamata`: ora, numero, nome/ruolo, esito/note
- `Appuntamento`: data, ora, durata, titolo, piattaforma, link, note; property
  `is_past/is_today/is_upcoming/data_label`
- `Allegato`: nome, dimensione (con label KB/MB), path relativo, uploaded_at
- Stale threshold: Critico >24h, Alto >48h, Moderato/Basso >120h

**Topbar context processor** (disponibile in ogni template)
- `topbar_aperti`, `topbar_critici`, `topbar_archivio`, `topbar_prossimo_appt`

**Migrazione DB automatica** — al boot controlla e aggiunge colonne mancanti con
`ALTER TABLE` idempotente (attualmente: `presa_in_carico DATETIME`)

## Bug aperti

1. **`app.py` riga 20 — indentazione mancante**: `UPLOAD_FOLDER=UPLOAD_FOLDER,`
   non è indentato come le altre chiavi del `config.update()`. Cosmetic, non rompe
   nulla (Python ignora indentazione dentro parentesi bilanciate).

2. **Commento main.js sezione 4**: dice ancora `// UPLOAD ALLEGATI via fetch()`
   ma l'implementazione usa XMLHttpRequest. Solo documentazione interna errata.

3. **Appuntamenti da ticket chiusi nella vista `/appuntamenti`**: `appuntamenti_view`
   non filtra per `stato != 'Chiuso'`, quindi appuntamenti passati di ticket chiusi
   compaiono nella sezione "Passati". Potrebbe essere intenzionale o no.

4. **`presa_in_carico` esclusa dall'autosave**: il draft salva solo i campi testo
   base. Modificare presa in carico e uscire senza salvare manualmente la perde.

5. ~~**Timestamp UTC**~~ — risolto: tutti i `datetime.utcnow()` sostituiti con
   `datetime.now()` in models.py e app.py. Record preesistenti nel DB resteranno
   sfasati ma si correggeranno sui nuovi salvataggi.

## Sessioni

### 2026-04-26 — Costruzione completa + feature aggiuntive
**Costruito da zero:**
- `models.py`, `app.py`, `base.html`, `dashboard.html`, `ticket.html`,
  `main.js`, `archive.html`, `appointments.html`, `main.css`

**Bug risolti:**
- `NOT NULL constraint failed: tickets.titolo` — `db.session.flush()` avveniva
  prima di `_apply_form_to_ticket()` per i nuovi ticket; risolto invertendo l'ordine
- Upload allegato eseguito due volte — `onclick` sul pulsante statico +
  event delegation su `#flist`; rimosso `onclick` dal template

**Feature aggiunte post-build:**
- Campo `presa_in_carico` (DateTime, nullable) con migrazione automatica al boot
- Pill informativi nel ticket header (ultimo aggiornamento + presa in carico)
- `presa_in_carico_label` in dashboard card footer e archivio body espanso
- Progress bar visiva per upload file (XHR con `xhr.upload.progress`)
- Rimosso limite 50 MB su upload (app locale)
- `handleDrop` reso asincrono per progress bar su file multipli in sequenza

### 2026-04-28 — Migliorie UI, campo telefono appuntamenti, notifiche browser
**Miglioria 1 — Textarea auto-height:**
- Implementata con pattern CSS grid `fta-wrap` dopo vari tentativi falliti
  con `field-sizing`, JS/`autoResizeTextarea`, `requestAnimationFrame` doppio,
  e `setTimeout(150)` — tutti bloccati da specificity CSS o timing del rendering
- Pattern finale: `div.fta-wrap > textarea.fta`; sizing gestito esclusivamente
  da `.fta-wrap::after` (pseudo-elemento che replica `data-value`) e `.fta-wrap .fta`
- main.js sincronizza solo `data-value` su `input`; nessuna manipolazione di altezza
- Rimosso `.fta.lg` (superfluo); `.fta.fta-xs` mantiene `min-height: 52px / max-height: 200px`
- Pulizia residui: rimossi `field-sizing`, `overflow-y: hidden`, `min-height` da `.fta` base

**Miglioria 2 — Campo telefono per appuntamenti:**
- Nuova colonna `telefono_appt VARCHAR(30)` in `appuntamenti` con migrazione
  automatica al boot (idempotente via `sa_inspect`)
- Quando piattaforma = "Telefono": il campo link riunione sparisce e appare
  select prefisso (+39 predefinito, 8 paesi + Altro) + input `type="tel"`
- `togglePiattaformaFields(sel)` in main.js gestisce il toggle; si inizializza
  al caricamento per appuntamenti già salvati come Telefono
- `addAppt()` aggiornato per includere entrambi i campi nelle card dinamiche

**Miglioria 3 — Notifiche browser appuntamenti:**
- Nuovo endpoint `GET /api/prossimi-appuntamenti` — restituisce JSON con
  appuntamenti di oggi entro i prossimi 30 minuti (solo ticket non chiusi)
- Sezione 10 in main.js: `checkNotifiche()` (fetch + `new Notification()`),
  `_avviaNotifiche()` (polling ogni 60s, avvio singolo), `richiestaNotifiche()`
  (handler bottone, richiede permesso), `_aggiornaBottoneNotifiche()` (stato UI)
- Set `_notificheFired` in-memory previene notifiche duplicate nella sessione
- Pulsante campanella in topbar (`#notif-btn`): usa classi `.nb` / `.nb.on`
  esistenti; si colora di blu se autorizzato, sbiadisce se bloccato, scompare
  se le Notification API non sono supportate

**Bug risolti:**
- Bug 1 (indentazione `UPLOAD_FOLDER`) — corretto
- Bug 2 (commento sezione 4 main.js "via fetch()") — corretto
- Bug 5 (timestamp UTC) — tutti i `datetime.utcnow()` sostituiti con `datetime.now()`

**Bug ancora aperti:**
- Bug 3 — Appuntamenti di ticket chiusi visibili nella sezione Passati di `/appuntamenti`
- Bug 4 — `presa_in_carico` non salvata dall'autosave (solo su salvataggio manuale)

### 2026-05-05 — Nuove funzionalità, packaging exe, push GitHub

**Funzionalità aggiunte:**
- Campo `segnalazione_cliente` (Text, nullable) con migrazione automatica al boot
- Tab Info ristrutturato in layout a due colonne (55% campi / 45% segnalazione cliente)
- Ricerca globale in topbar: input 220→320px focus, dropdown 420px, estratto testo
  contestuale 60 char prima/dopo la parola trovata
- Favicon SVG (`static/favicon.svg`) — scudo con croce blu su sfondo #161B22
- `.form-page` portato a `width: 100%` — form ticket occupa tutta la larghezza

**Packaging Windows exe:**
- `version.py` — `__version__ = '1.0.0'`, `GITHUB_REPO = 'Fox-Anywhere/secticket'`
- `updater.py` — controlla GitHub Releases API, scarica nuovo exe, batch script per
  sostituzione a caldo, `sys.exit(0)` per rilasciare lock
- `run.py` — entry point PyInstaller: risolve `sys._MEIPASS`, percorsi AppData,
  migrazione DB primo avvio, Flask in thread non-daemon, browser auto-open,
  update check con `ctypes.MessageBoxW`
- `secticket.spec` — bundle one-file, `console=False`, datas: templates/static/styles
- `app.py` modificato: `create_app(db_path, upload_folder, base_dir)` con default
  relativi per dev; `template_folder`/`static_folder` espliciti; URI SQLite assoluto
- Build completato: `dist\SecTicket.exe` (15.2 MB), PyInstaller 6.16.0, Python 3.13.2
- DB migrato correttamente in `%APPDATA%\SecTicket\secticket.db`

**Security review e push GitHub:**
- `SECRET_KEY` spostato in `os.environ.get('SECRET_KEY', 'secticket-local-dev-key-change-in-prod')`
- Avatar `DV` → `ST` (SecTicket, neutro)
- `.gitignore` creato: esclude DB, uploads, `__pycache__`, dist/build, `.claude/`
- Push iniziale: `Fox-Anywhere/secticket`, branch `main`, 18 file, 4200 righe

**Prossimi step:**
- Creare GitHub Release v1.0.0 e caricare `dist\SecTicket.exe` come asset
- Testare flusso auto-update end-to-end (v1.0.0 → v1.0.1)