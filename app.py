import os
from datetime import datetime, date

from flask import (Flask, render_template, request, redirect,
                   url_for, jsonify, send_from_directory)
from sqlalchemy import case
from werkzeug.utils import secure_filename

from models import db, Ticket, Chiamata, Appuntamento, Allegato

def create_app(db_path=None, upload_folder=None, base_dir=None):
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    if db_path is None:
        db_path = os.path.join(base_dir, 'secticket.db')
    if upload_folder is None:
        upload_folder = os.path.join(base_dir, 'uploads')

    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, 'templates'),
        static_folder=os.path.join(base_dir, 'static'),
    )
    app.config.update(
        SQLALCHEMY_DATABASE_URI='sqlite:///' + db_path.replace('\\', '/'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.environ.get('SECRET_KEY', 'secticket-local-dev-key-change-in-prod'),
        UPLOAD_FOLDER=upload_folder,
    )

    db.init_app(app)
    with app.app_context():
        db.create_all()
        from sqlalchemy import inspect as sa_inspect
        inspector = sa_inspect(db.engine)
        cols = [c['name'] for c in inspector.get_columns('tickets')]
        if 'presa_in_carico' not in cols:
            with db.engine.connect() as conn:
                conn.execute(db.text(
                    "ALTER TABLE tickets ADD COLUMN presa_in_carico DATETIME"
                ))
                conn.commit()
        if 'segnalazione_cliente' not in cols:
            with db.engine.connect() as conn:
                conn.execute(db.text(
                    "ALTER TABLE tickets ADD COLUMN segnalazione_cliente TEXT"
                ))
                conn.commit()
        appt_cols = [c['name'] for c in inspector.get_columns('appuntamenti')]
        if 'telefono_appt' not in appt_cols:
            with db.engine.connect() as conn:
                conn.execute(db.text(
                    "ALTER TABLE appuntamenti ADD COLUMN telefono_appt VARCHAR(30)"
                ))
                conn.commit()

    # ------------------------------------------------------------------
    # Serve styles/tokens.css (non è dentro static/)
    # ------------------------------------------------------------------
    @app.route('/styles/<path:filename>')
    def styles_file(filename):
        return send_from_directory(os.path.join(base_dir, 'styles'), filename)

    # ------------------------------------------------------------------
    # Context processor — dati topbar disponibili in ogni template
    # ------------------------------------------------------------------
    @app.context_processor
    def topbar_context():
        aperti = Ticket.query.filter(Ticket.stato != 'Chiuso').count()
        critici = Ticket.query.filter(
            Ticket.stato != 'Chiuso',
            Ticket.urgenza == 'Critico'
        ).count()
        archivio_count = Ticket.query.filter(Ticket.stato == 'Chiuso').count()

        prossimo_appt = None
        today = date.today()
        now = datetime.now()
        all_appts = (
            Appuntamento.query
            .join(Ticket)
            .filter(Ticket.stato != 'Chiuso')
            .order_by(Appuntamento.data, Appuntamento.ora)
            .all()
        )
        future = []
        for a in all_appts:
            if not a.data:
                continue
            if a.data > today:
                future.append(a)
            elif a.data == today and a.ora:
                try:
                    h, m = map(int, a.ora.split(':'))
                    appt_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
                    if appt_dt > now:
                        future.append(a)
                except ValueError:
                    pass
        if future:
            prossimo_appt = min(future, key=lambda a: (a.data, a.ora or ''))

        return dict(
            topbar_aperti=aperti,
            topbar_critici=critici,
            topbar_archivio=archivio_count,
            topbar_prossimo_appt=prossimo_appt,
        )

    # ------------------------------------------------------------------
    # Helpers interni
    # ------------------------------------------------------------------
    def _urgenza_order():
        return case(
            (Ticket.urgenza == 'Critico', 1),
            (Ticket.urgenza == 'Alto', 2),
            (Ticket.urgenza == 'Moderato', 3),
            (Ticket.urgenza == 'Basso', 4),
            else_=5,
        )

    def _next_numero():
        last = Ticket.query.order_by(Ticket.id.desc()).first()
        if not last:
            return 'TK-0001'
        try:
            n = int(last.numero.split('-')[1]) + 1
        except (IndexError, ValueError):
            n = Ticket.query.count() + 1
        return f'TK-{n:04d}'

    def _apply_form_to_ticket(ticket, form):
        ticket.titolo = form.get('titolo', '').strip() or '(senza titolo)'
        ticket.cliente = form.get('cliente', '').strip() or None
        ticket.stato = form.get('stato', 'Pendente cliente')
        ticket.urgenza = form.get('urgenza', 'Moderato')
        ticket.vendor = form.get('vendor') or None
        ticket.ticket_vendor = form.get('ticket_vendor', '').strip() or None
        ticket.modello = form.get('modello', '').strip() or None
        ticket.serial_number = form.get('serial_number', '').strip() or None
        ticket.firmware = form.get('firmware', '').strip() or None
        ticket.tags = form.get('tags', '').strip() or None
        ticket.descrizione = form.get('descrizione', '').strip() or None
        ticket.logbook = form.get('logbook', '').strip() or None
        ticket.segnalazione_cliente = form.get('segnalazione_cliente', '').strip() or None
        ticket.prossima_azione = form.get('prossima_azione', '').strip() or None
        raw_date = form.get('data_prossima_azione', '').strip()
        if raw_date:
            try:
                ticket.data_prossima_azione = date.fromisoformat(raw_date)
            except ValueError:
                ticket.data_prossima_azione = None
        else:
            ticket.data_prossima_azione = None

        raw_pic_data = form.get('presa_in_carico_data', '').strip()
        raw_pic_ora  = form.get('presa_in_carico_ora', '').strip()
        if raw_pic_data:
            try:
                ora_str = raw_pic_ora if raw_pic_ora else '00:00'
                ticket.presa_in_carico = datetime.strptime(
                    f"{raw_pic_data} {ora_str}", "%Y-%m-%d %H:%M"
                )
            except ValueError:
                ticket.presa_in_carico = None
        else:
            ticket.presa_in_carico = None

    def _save_chiamate(ticket_id, form):
        Chiamata.query.filter_by(ticket_id=ticket_id).delete()
        oras = form.getlist('chiamata_ora[]')
        numeri = form.getlist('chiamata_numero[]')
        nomi = form.getlist('chiamata_nome[]')
        esiti = form.getlist('chiamata_esito[]')
        count = max(len(oras), len(numeri), len(nomi), len(esiti), 0)
        for i in range(count):
            ora = oras[i] if i < len(oras) else ''
            num = numeri[i] if i < len(numeri) else ''
            nome = nomi[i] if i < len(nomi) else ''
            esito = esiti[i] if i < len(esiti) else ''
            if not any([ora, num, nome, esito]):
                continue
            db.session.add(Chiamata(
                ticket_id=ticket_id,
                ora=ora or None,
                numero_telefono=num or None,
                nome_ruolo=nome or None,
                esito_note=esito or None,
            ))

    def _save_appuntamenti(ticket_id, form):
        Appuntamento.query.filter_by(ticket_id=ticket_id).delete()
        dates = form.getlist('appt_data[]')
        oras = form.getlist('appt_ora[]')
        durate = form.getlist('appt_durata[]')
        titoli = form.getlist('appt_titolo[]')
        piattaforme = form.getlist('appt_piattaforma[]')
        links = form.getlist('appt_link[]')
        telefoni = form.getlist('appt_telefono[]')
        note = form.getlist('appt_note[]')
        count = max(len(dates), len(titoli), 0)
        for i in range(count):
            d = dates[i] if i < len(dates) else ''
            t = titoli[i] if i < len(titoli) else ''
            l = links[i] if i < len(links) else ''
            n = note[i] if i < len(note) else ''
            if not any(v.strip() for v in [d, t, l, n]):
                continue
            parsed_date = None
            if d:
                try:
                    parsed_date = date.fromisoformat(d)
                except ValueError:
                    pass
            parsed_durata = None
            raw_dur = durate[i] if i < len(durate) else ''
            if raw_dur:
                try:
                    parsed_durata = int(raw_dur)
                except ValueError:
                    pass
            db.session.add(Appuntamento(
                ticket_id=ticket_id,
                data=parsed_date,
                ora=(oras[i] if i < len(oras) else '') or None,
                durata_min=parsed_durata,
                titolo=t or None,
                piattaforma=(piattaforme[i] if i < len(piattaforme) else '') or None,
                link_riunione=l or None,
                telefono_appt=(telefoni[i] if i < len(telefoni) else '') or None,
                note_partecipanti=n or None,
            ))

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------

    @app.route('/')
    def dashboard():
        filtro = request.args.get('filtro', 'tutti')
        q = Ticket.query.filter(Ticket.stato != 'Chiuso')
        if filtro == 'pendente-cliente':
            q = q.filter(Ticket.stato == 'Pendente cliente')
        elif filtro == 'pendente-vendor':
            q = q.filter(Ticket.stato == 'Pendente vendor')
        elif filtro == 'monitoraggio':
            q = q.filter(Ticket.stato == 'Monitoraggio')
        elif filtro == 'critico':
            q = q.filter(Ticket.urgenza == 'Critico')
        elif filtro == 'alto':
            q = q.filter(Ticket.urgenza == 'Alto')
        tickets = q.order_by(_urgenza_order(), Ticket.last_updated.asc()).all()
        return render_template('dashboard.html', tickets=tickets, filtro_attivo=filtro)

    @app.route('/archivio')
    def archivio():
        tickets = (
            Ticket.query
            .filter(Ticket.stato == 'Chiuso')
            .order_by(Ticket.last_updated.desc())
            .all()
        )
        return render_template('archive.html', tickets=tickets)

    @app.route('/appuntamenti')
    def appuntamenti_view():
        all_appts = (
            Appuntamento.query
            .join(Ticket)
            .order_by(Appuntamento.data, Appuntamento.ora)
            .all()
        )
        oggi = [a for a in all_appts if a.is_today and a.is_upcoming]
        prossimi = [a for a in all_appts if not a.is_today and a.is_upcoming]
        passati = sorted(
            [a for a in all_appts if a.is_past],
            key=lambda a: (a.data, a.ora or ''),
            reverse=True,
        )
        return render_template('appointments.html',
                               oggi=oggi, prossimi=prossimi, passati=passati)

    @app.route('/ticket/nuovo')
    def ticket_nuovo():
        return render_template('ticket.html', ticket=None,
                               nuovo_numero=_next_numero())

    @app.route('/ticket/<int:ticket_id>')
    def ticket_detail(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        return render_template('ticket.html', ticket=ticket, nuovo_numero=None)

    @app.route('/ticket/salva', methods=['POST'])
    def ticket_salva():
        ticket_id = request.form.get('ticket_id', '').strip()
        if ticket_id:
            ticket = Ticket.query.get_or_404(int(ticket_id))
        else:
            ticket = Ticket(numero=request.form.get('numero') or _next_numero())
            _apply_form_to_ticket(ticket, request.form)
            ticket.last_updated = datetime.now()
            db.session.add(ticket)
            db.session.flush()  # popola ticket.id per le relazioni
            _save_chiamate(ticket.id, request.form)
            _save_appuntamenti(ticket.id, request.form)
            db.session.commit()
            return redirect(url_for('ticket_detail', ticket_id=ticket.id))

        _apply_form_to_ticket(ticket, request.form)
        ticket.last_updated = datetime.now()  # SOLO qui, mai nell'autosave

        _save_chiamate(ticket.id, request.form)
        _save_appuntamenti(ticket.id, request.form)

        db.session.commit()
        return redirect(url_for('ticket_detail', ticket_id=ticket.id))

    @app.route('/ticket/<int:ticket_id>/chiudi', methods=['POST'])
    def ticket_chiudi(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        ticket.stato = 'Chiuso'
        ticket.last_updated = datetime.now()
        db.session.commit()
        return redirect(url_for('archivio'))

    @app.route('/ticket/<int:ticket_id>/delete', methods=['POST'])
    def ticket_delete(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        for allegato in ticket.allegati:
            if allegato.path_relativo:
                full_path = os.path.join(
                    app.config['UPLOAD_FOLDER'], allegato.path_relativo
                )
                try:
                    os.remove(full_path)
                except OSError:
                    pass
        folder = os.path.join(app.config['UPLOAD_FOLDER'], str(ticket_id))
        try:
            os.rmdir(folder)
        except OSError:
            pass
        db.session.delete(ticket)
        db.session.commit()
        return redirect(url_for('dashboard'))

    @app.route('/ticket/<int:ticket_id>/draft', methods=['POST'])
    def ticket_draft(ticket_id):
        """Autosave — aggiorna solo draft_at, MAI last_updated."""
        ticket = Ticket.query.get_or_404(ticket_id)
        data = request.get_json(silent=True) or {}
        autosave_fields = [
            'titolo', 'cliente', 'stato', 'urgenza', 'vendor', 'ticket_vendor',
            'modello', 'serial_number', 'firmware', 'tags',
            'descrizione', 'logbook', 'segnalazione_cliente', 'prossima_azione',
        ]
        for field in autosave_fields:
            if field in data:
                setattr(ticket, field, data[field] or None)
        ticket.draft_at = datetime.now()
        db.session.commit()
        return jsonify({
            'status': 'ok',
            'draft_at': ticket.draft_at.strftime('%H:%M:%S'),
        })

    @app.route('/ticket/<int:ticket_id>/upload', methods=['POST'])
    def ticket_upload(ticket_id):
        Ticket.query.get_or_404(ticket_id)
        if 'file' not in request.files:
            return jsonify({'error': 'Nessun file'}), 400
        f = request.files['file']
        if not f.filename:
            return jsonify({'error': 'Nome file vuoto'}), 400

        filename = secure_filename(f.filename)
        folder = os.path.join(app.config['UPLOAD_FOLDER'], str(ticket_id))
        os.makedirs(folder, exist_ok=True)
        save_path = os.path.join(folder, filename)
        f.save(save_path)

        allegato = Allegato(
            ticket_id=ticket_id,
            nome_file=filename,
            dimensione_bytes=os.path.getsize(save_path),
            path_relativo=os.path.join(str(ticket_id), filename),
        )
        db.session.add(allegato)
        db.session.commit()
        return jsonify({
            'status': 'ok',
            'id': allegato.id,
            'nome_file': filename,
            'dimensione': allegato.dimensione_label,
        })

    @app.route('/ticket/<int:ticket_id>/allegato/<int:allegato_id>/delete',
               methods=['POST'])
    def allegato_delete(ticket_id, allegato_id):
        allegato = Allegato.query.filter_by(
            id=allegato_id, ticket_id=ticket_id
        ).first_or_404()
        if allegato.path_relativo:
            full_path = os.path.join(
                app.config['UPLOAD_FOLDER'], allegato.path_relativo
            )
            try:
                os.remove(full_path)
            except OSError:
                pass
        db.session.delete(allegato)
        db.session.commit()
        return jsonify({'status': 'ok'})

    @app.route('/api/prossimi-appuntamenti')
    def api_prossimi_appuntamenti():
        today = date.today()
        now = datetime.now()
        appts = (
            Appuntamento.query
            .join(Ticket)
            .filter(Ticket.stato != 'Chiuso', Appuntamento.data == today)
            .order_by(Appuntamento.ora)
            .all()
        )
        risultati = []
        for a in appts:
            if not a.ora:
                continue
            try:
                h, m = map(int, a.ora.split(':'))
            except ValueError:
                continue
            appt_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
            delta = (appt_dt - now).total_seconds() / 60
            if 0 <= delta <= 30:
                risultati.append({
                    'id': a.id,
                    'titolo': a.titolo or '—',
                    'ora': a.ora,
                    'minuti_mancanti': int(delta),
                    'ticket_numero': a.ticket.numero,
                    'ticket_cliente': a.ticket.cliente or '',
                })
        return jsonify({'appuntamenti': risultati})

    @app.route('/api/cerca')
    def api_cerca():
        def _estratto(testo, q, ctx=60):
            if not testo:
                return ''
            idx = testo.lower().find(q.lower())
            if idx == -1:
                return ''
            start = max(0, idx - ctx)
            end   = min(len(testo), idx + len(q) + ctx)
            prefix = '…' if start > 0 else ''
            suffix = '…' if end < len(testo) else ''
            return prefix + testo[start:end] + suffix

        q = request.args.get('q', '').strip()
        if len(q) < 2:
            return jsonify({'risultati': []})
        like = f'%{q}%'
        tickets = Ticket.query.filter(
            db.or_(
                Ticket.numero.ilike(like),
                Ticket.titolo.ilike(like),
                Ticket.cliente.ilike(like),
                Ticket.descrizione.ilike(like),
                Ticket.logbook.ilike(like),
                Ticket.segnalazione_cliente.ilike(like),
                Ticket.serial_number.ilike(like),
                Ticket.ticket_vendor.ilike(like),
            )
        ).order_by(Ticket.last_updated.desc()).limit(30).all()
        risultati = []
        for t in tickets:
            estratto = ''
            for campo in [t.segnalazione_cliente, t.descrizione, t.logbook]:
                estratto = _estratto(campo, q)
                if estratto:
                    break
            risultati.append({
                'id': t.id,
                'numero': t.numero,
                'titolo': t.titolo,
                'cliente': t.cliente or '',
                'urgenza': t.urgenza,
                'stato': t.stato,
                'estratto': estratto,
            })
        return jsonify({'risultati': risultati})

    @app.route('/download/<int:ticket_id>/<path:filename>')
    def download(ticket_id, filename):
        folder = os.path.join(app.config['UPLOAD_FOLDER'], str(ticket_id))
        return send_from_directory(folder, filename, as_attachment=True)

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
