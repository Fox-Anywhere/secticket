# SecTicket

> **Archiviato — non più mantenuto.** Il lavoro è proseguito in FluxDesk. Il codice resta disponibile così com'è.
> _Archived, no longer maintained: superseded by FluxDesk._
>
> Progetto sviluppato con l'intelligenza artificiale (Claude Code) / built with AI coding agents.

Web app per ticketing di sicurezza informatica
(firewall troubleshooting, vendor TAC, clienti).

> **English:** a local ticketing app for security operations work — firewall troubleshooting, vendor TAC cases,
> customer calls and appointments. Flask + SQLite, packaged as a single Windows exe with auto-update from GitHub Releases.
> Everything stays on your PC.

## Installazione rapida (consigliata)

1. Vai su GitHub Releases e scarica `SecTicket.exe`
2. Mettilo in una cartella a tua scelta
3. Doppio click — si apre il browser automaticamente
4. Il database viene creato automaticamente
   in `%APPDATA%\SecTicket\` al primo avvio
5. Nessuna installazione richiesta

## Primo avvio — avviso di Windows

Al primo avvio Windows potrebbe mostrare
un avviso di sicurezza "App non riconosciuta".
È normale per applicazioni non firmate.
Clicca "Ulteriori informazioni" → "Esegui comunque".
Questo avviso appare solo al primo avvio.

## Avvio da terminale (se doppio click non funziona)

Apri cmd, vai nella cartella dell'exe e scrivi:

```
SecTicket.exe
```

## Dati e backup

- Il database si trova in `%APPDATA%\SecTicket\secticket.db`
- Per fare un backup copia quel file
- Gli allegati sono in `%APPDATA%\SecTicket\uploads\`

## Aggiornamenti

All'avvio l'app controlla automaticamente
se c'è una nuova versione su GitHub.
Se disponibile, chiede conferma prima di scaricare.

## Sviluppo locale (solo per sviluppatori)

Requisiti: Python 3.10+

```
pip install -r requirements.txt
python app.py
```

Apri http://localhost:5000

## Note

- L'app gira in locale, nessun dato viene inviato a server esterni
- Il database NON è incluso nel repository
- Per supporto apri una Issue su GitHub
