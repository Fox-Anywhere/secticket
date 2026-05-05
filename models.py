from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)
    titolo = db.Column(db.String(200), nullable=False)
    cliente = db.Column(db.String(100))
    stato = db.Column(db.String(30), nullable=False, default='Pendente cliente')
    urgenza = db.Column(db.String(20), nullable=False, default='Moderato')
    vendor = db.Column(db.String(50))
    ticket_vendor = db.Column(db.String(50))
    modello = db.Column(db.String(100))
    serial_number = db.Column(db.String(100))
    firmware = db.Column(db.String(100))
    tags = db.Column(db.String(300))
    descrizione = db.Column(db.Text)
    logbook = db.Column(db.Text)
    segnalazione_cliente = db.Column(db.Text)
    prossima_azione = db.Column(db.String(200))
    data_prossima_azione = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.now, nullable=False)
    draft_at = db.Column(db.DateTime)
    presa_in_carico = db.Column(db.DateTime, nullable=True)

    chiamate = db.relationship(
        'Chiamata', backref='ticket', lazy=True,
        cascade='all, delete-orphan',
        order_by='Chiamata.ora'
    )
    appuntamenti = db.relationship(
        'Appuntamento', backref='ticket', lazy=True,
        cascade='all, delete-orphan',
        order_by='Appuntamento.data, Appuntamento.ora'
    )
    allegati = db.relationship(
        'Allegato', backref='ticket', lazy=True,
        cascade='all, delete-orphan',
        order_by='Allegato.uploaded_at'
    )

    @property
    def urgenza_slug(self):
        return self.urgenza.lower()

    @property
    def hours_since_update(self):
        delta = datetime.now() - self.last_updated
        return delta.total_seconds() / 3600

    @property
    def stale_threshold_hours(self):
        if self.urgenza == 'Critico':
            return 24
        elif self.urgenza == 'Alto':
            return 48
        return 120  # 5 giorni per Moderato/Basso

    @property
    def is_stale(self):
        return self.hours_since_update > self.stale_threshold_hours

    @property
    def update_label(self):
        """Human-readable label for last_updated."""
        h = self.hours_since_update
        if h < 1:
            mins = max(int(h * 60), 1)
            return f"{mins} min fa"
        elif h < 24:
            return f"{int(h)} ore fa"
        elif h < 48:
            return "ieri"
        else:
            return f"{int(h / 24)} gg fa"

    @property
    def presa_in_carico_label(self):
        dt = self.presa_in_carico or self.created_at
        return dt.strftime('%d/%m/%Y %H:%M')

    @property
    def created_label(self):
        """Human-readable label for ticket age."""
        delta = datetime.now() - self.created_at
        hours = delta.total_seconds() / 3600
        if hours < 24:
            return f"{int(hours)} ore fa"
        else:
            return f"{int(hours / 24)} gg fa"

    @property
    def prossimo_appuntamento(self):
        """Returns the next future appointment, or None."""
        today = date.today()
        now = datetime.now()
        future = []
        for a in self.appuntamenti:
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
        return min(future, key=lambda a: (a.data, a.ora or '')) if future else None

    def __repr__(self):
        return f'<Ticket {self.numero}: {self.titolo}>'


class Chiamata(db.Model):
    __tablename__ = 'chiamate'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=False)
    data = db.Column(db.Date, default=date.today)
    ora = db.Column(db.String(5))
    numero_telefono = db.Column(db.String(30))
    nome_ruolo = db.Column(db.String(100))
    esito_note = db.Column(db.String(500))

    def __repr__(self):
        return f'<Chiamata {self.ora} {self.nome_ruolo}>'


class Appuntamento(db.Model):
    __tablename__ = 'appuntamenti'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=False)
    data = db.Column(db.Date)
    ora = db.Column(db.String(5))
    durata_min = db.Column(db.Integer)
    titolo = db.Column(db.String(200))
    piattaforma = db.Column(db.String(50))
    link_riunione = db.Column(db.String(500))
    telefono_appt = db.Column(db.String(30))
    note_partecipanti = db.Column(db.Text)

    @property
    def is_past(self):
        if not self.data:
            return False
        today = date.today()
        if self.data < today:
            return True
        if self.data == today and self.ora:
            try:
                now = datetime.now()
                h, m = map(int, self.ora.split(':'))
                appt_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
                return now > appt_dt
            except ValueError:
                pass
        return False

    @property
    def is_today(self):
        return self.data == date.today() if self.data else False

    @property
    def is_upcoming(self):
        return not self.is_past

    @property
    def data_label(self):
        """Display-friendly date+time string."""
        if not self.data:
            return '—'
        today = date.today()
        ora = f' · {self.ora}' if self.ora else ''
        if self.data == today:
            return f'Oggi{ora}'
        delta = (self.data - today).days
        if delta == 1:
            return f'Domani · {self.data.strftime("%d/%m")}{ora}'
        return f'{self.data.strftime("%a %d/%m")}{ora}'

    def __repr__(self):
        return f'<Appuntamento {self.data} {self.ora} {self.titolo}>'


class Allegato(db.Model):
    __tablename__ = 'allegati'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=False)
    nome_file = db.Column(db.String(255), nullable=False)
    dimensione_bytes = db.Column(db.Integer)
    path_relativo = db.Column(db.String(500))
    uploaded_at = db.Column(db.DateTime, default=datetime.now)

    @property
    def dimensione_label(self):
        if not self.dimensione_bytes:
            return '—'
        b = self.dimensione_bytes
        if b < 1024:
            return f'{b} B'
        elif b < 1_048_576:
            return f'{b // 1024} KB'
        return f'{b / 1_048_576:.1f} MB'

    def __repr__(self):
        return f'<Allegato {self.nome_file}>'
