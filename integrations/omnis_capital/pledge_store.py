"""Durable exclusive synthetic reservations; not a legal lien registry."""
import sqlite3,json
from copy import deepcopy
from .lifecycle_contracts import context
from .contracts import digest,text

class PledgeStore:
    def __init__(self,path,authorize):
        if not callable(authorize):raise TypeError('Trusted authorization callback required')
        self.authorize=authorize
        self.db=sqlite3.connect(path,timeout=10,isolation_level=None)
        self.db.executescript("""CREATE TABLE IF NOT EXISTS assets(asset TEXT PRIMARY KEY, serial TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY, asset TEXT NOT NULL, serial TEXT NOT NULL, body TEXT NOT NULL, hash TEXT NOT NULL, released INTEGER NOT NULL DEFAULT 0);
        CREATE UNIQUE INDEX IF NOT EXISTS active_asset ON reservations(asset) WHERE released=0;
        CREATE UNIQUE INDEX IF NOT EXISTS active_serial ON reservations(serial) WHERE released=0;""")
    def reserve(self,ctx,*,serial_number,reservation_id,actor):
        context(ctx,ctx);text(serial_number);text(reservation_id)
        if not serial_number.startswith('SYNTHETIC-') or not reservation_id.startswith('synthetic-'):raise ValueError('Fabricated identifiers required')
        body=dict(context=deepcopy(ctx),serial_number=serial_number,reservation_id=reservation_id,reservation_version=1,synthetic=True,commercial_status='HOLD',legal_lien=False)
        encoded=json.dumps(body,sort_keys=True,separators=(',',':')); fingerprint=digest(body)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if self.authorize(actor,'reserve',deepcopy(ctx)) is not True:raise PermissionError('Reservation denied')
            prior=self.db.execute('SELECT body,hash,released FROM reservations WHERE id=?',(reservation_id,)).fetchone()
            if prior:
                if prior[1]!=fingerprint or prior[2]:raise ValueError('Conflicting or released reservation retry')
                self.db.commit();return json.loads(prior[0])
            identity=self.db.execute('SELECT serial FROM assets WHERE asset=?',(ctx['equipment_asset_id'],)).fetchone()
            if identity and identity[0]!=serial_number:raise ValueError('Asset serial changed')
            if not identity:self.db.execute('INSERT INTO assets VALUES(?,?)',(ctx['equipment_asset_id'],serial_number))
            self.db.execute('INSERT INTO reservations(id,asset,serial,body,hash) VALUES(?,?,?,?,?)',(reservation_id,ctx['equipment_asset_id'],serial_number,encoded,fingerprint))
            self.db.commit();return body
        except BaseException:self.db.rollback();raise
    def release(self,reservation_id,*,actor):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT body FROM reservations WHERE id=?',(reservation_id,)).fetchone()
            if not row:raise ValueError('Unknown reservation')
            ctx=json.loads(row[0])['context']
            if self.authorize(actor,'release',ctx) is not True:raise PermissionError('Release denied')
            self.db.execute('UPDATE reservations SET released=1 WHERE id=?',(reservation_id,));self.db.commit()
        except BaseException:self.db.rollback();raise
    def history(self):
        return [dict(json.loads(r[0]),released=bool(r[1])) for r in self.db.execute('SELECT body,released FROM reservations ORDER BY rowid')]
    def close(self):self.db.close()
