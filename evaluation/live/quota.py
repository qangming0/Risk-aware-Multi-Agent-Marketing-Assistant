"""Durable local accounting. Reservations precede transport, including repairs and retries.

This ledger cannot observe account usage by other applications. Unknown/crashed usage retains
its conservative reservation; it is never counted as free. SQLite transactions serialize quota
reservations between locally cooperating experiments.
"""
import json
from pathlib import Path
import sqlite3
import time
from datetime import datetime,timezone
from marketing_team.providers import CallBudgetExceeded,ProviderError
from .security import sanitize


class QuotaStop(CallBudgetExceeded):
    pass


class UsageLedger:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path,timeout=10,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS experiments (
          id TEXT PRIMARY KEY, identity TEXT NOT NULL, started REAL NOT NULL,
          logical INTEGER NOT NULL DEFAULT 0, consecutive_failures INTEGER NOT NULL DEFAULT 0,
          stop_reason TEXT, response_model TEXT);
        CREATE TABLE IF NOT EXISTS attempts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, experiment TEXT NOT NULL, provider TEXT NOT NULL,
          model TEXT, quota_scope TEXT NOT NULL, case_id TEXT NOT NULL, unit TEXT NOT NULL, agent TEXT NOT NULL,
          kind TEXT NOT NULL, repair INTEGER NOT NULL, timestamp REAL NOT NULL,
          status TEXT NOT NULL, category TEXT, reserved_tokens INTEGER NOT NULL, charge_tokens INTEGER NOT NULL,
          prompt_tokens INTEGER, completion_tokens INTEGER, total_tokens INTEGER, latency_ms REAL,
          retry_reason TEXT, raw_content TEXT, validation TEXT, response_model TEXT, retry_after_until REAL);
        ''')
        self.db.execute('CREATE TABLE IF NOT EXISTS logical_calls (experiment TEXT NOT NULL, unit TEXT NOT NULL, timestamp REAL NOT NULL, agent TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS case_starts (experiment TEXT NOT NULL, unit TEXT NOT NULL, started REAL NOT NULL, PRIMARY KEY(experiment,unit))')
        self.db.execute('CREATE TABLE IF NOT EXISTS authorizations (authorization_sha256 TEXT PRIMARY KEY, experiment TEXT NOT NULL)')

    def bind_authorization(self,experiment,authorization_digest):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old=self.db.execute('SELECT experiment FROM authorizations WHERE authorization_sha256=?',(authorization_digest,)).fetchone()
            if old and old['experiment']!=experiment:
                raise ValueError('Authorization already belongs to another experiment; resume it instead')
            self.db.execute('INSERT OR IGNORE INTO authorizations VALUES(?,?)',(authorization_digest,experiment))
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK');raise

    def register(self,exp,identity,now):
        row=self.db.execute('SELECT identity FROM experiments WHERE id=?',(exp,)).fetchone()
        if row and row['identity']!=identity:raise ValueError('Incompatible experiment identity')
        if not row:self.db.execute('INSERT INTO experiments(id,identity,started) VALUES(?,?,?)',(exp,identity,now))

    def rows(self,exp):
        rows=[dict(r) for r in self.db.execute('SELECT * FROM attempts WHERE experiment=? ORDER BY id',(exp,))]
        for number,row in enumerate(rows,1):
            row['attempt_number']=number
            row['timestamp_utc']=datetime.fromtimestamp(row['timestamp'],timezone.utc).isoformat()
        return rows

    def experiment(self,exp):
        return dict(self.db.execute('SELECT * FROM experiments WHERE id=?',(exp,)).fetchone())

    def export(self,exp,path):
        Path(path).write_text(''.join(json.dumps(sanitize(r),ensure_ascii=False)+'\n' for r in self.rows(exp)))


class QuotaController:
    def __init__(self,ledger,experiment,budget,provider,model,quota_scope='local-default',clock=None,sleep=None):
        self.ledger=ledger;self.exp=experiment;self.budget=budget;self.provider=provider;self.model=model
        self.scope=quota_scope;self.clock=clock or time.time;self.sleep=sleep or time.sleep
        self.case='';self.unit='';self.agent='';self.case_started=self.clock()
        self.per_case_requests=None;self.per_case_logical_calls=None

    def case_context(self,case,unit):
        self.case=case;self.unit=unit
        self.ledger.db.execute('INSERT OR IGNORE INTO case_starts VALUES(?,?,?)',(self.exp,unit,self.clock()))
        self.case_started=self.ledger.db.execute('SELECT started FROM case_starts WHERE experiment=? AND unit=?',(self.exp,unit)).fetchone()[0]

    def deadlines(self,wait=0):
        now=self.clock();state=self.ledger.experiment(self.exp)
        if now+wait-state['started']>=self.budget.max_experiment_seconds:raise QuotaStop('Experiment deadline')
        if now+wait-self.case_started>=self.budget.max_case_seconds:raise QuotaStop('Case deadline')
        if state['stop_reason']:raise QuotaStop('Experiment stopped: '+state['stop_reason'])

    def logical(self,agent):
        self.deadlines();self.agent=agent
        db=self.ledger.db;db.execute('BEGIN IMMEDIATE')
        try:
            row=self.ledger.experiment(self.exp)
            if row['logical']>=self.budget.max_logical_calls:raise QuotaStop('Logical call budget')
            count=db.execute('SELECT count(*) FROM logical_calls WHERE experiment=? AND unit=?',(self.exp,self.unit)).fetchone()[0]
            if self.per_case_logical_calls is not None and count>=self.per_case_logical_calls:raise QuotaStop('Per-case logical budget')
            db.execute('INSERT INTO logical_calls VALUES(?,?,?,?)',(self.exp,self.unit,self.clock(),agent))
            db.execute('UPDATE experiments SET logical=logical+1 WHERE id=?',(self.exp,));db.execute('COMMIT')
        except BaseException:db.execute('ROLLBACK');raise

    def reserve(self,kind='completion',repair=False,retry_reason=None,input_estimate=0,model_override=None):
        self.deadlines()
        b=self.budget;db=self.ledger.db
        reserved=b.max_input_tokens_per_request+b.max_completion_tokens if kind=='completion' else 0
        if input_estimate>b.max_input_tokens_per_request:raise QuotaStop('Conservative input estimate exceeds approved input bound')
        provider=self.provider if kind=='completion' else 'tavily' if kind=='search' else self.provider
        # Waiting is bounded by the case/experiment deadline. Recompute after every sleep.
        while True:
            now=self.clock();wait=0
            db.execute('BEGIN IMMEDIATE')
            try:
                rows=self.ledger.rows(self.exp)
                if len(rows)>=b.max_requests:raise QuotaStop('Physical request budget')
                if self.per_case_requests is not None and sum(r['unit']==self.unit for r in rows)>=self.per_case_requests:
                    raise QuotaStop('Per-case physical request budget')
                if repair and sum(r['repair'] for r in rows)>=b.max_repairs:raise QuotaStop('Repair budget')
                if kind in ('search','image') and sum(r['kind']==kind for r in rows)>=getattr(b,'max_'+kind+'_requests'):
                    raise QuotaStop(kind+' request budget')
                charge=sum(r['charge_tokens'] for r in rows)
                if b.max_total_tokens is not None and charge+reserved>b.max_total_tokens:raise QuotaStop('Conservatively reserved total token budget')
                day_start=now-now%86400
                account=[dict(r) for r in db.execute('SELECT * FROM attempts WHERE provider=? AND quota_scope=? AND (timestamp>=? OR retry_after_until>?)',
                         (provider,self.scope,min(day_start,now-60,now-b.min_interval_seconds),now))]
                if b.requests_per_day is not None and sum(r['timestamp']>=day_start for r in account)>=b.requests_per_day:raise QuotaStop('Local daily quota exhausted')
                minute=[r for r in account if r['timestamp']>now-60]
                if len(minute)>=b.requests_per_minute:wait=max(wait,min(r['timestamp'] for r in minute)+60-now)
                if account:
                    wait=max(wait,max(r['timestamp'] for r in account)+b.min_interval_seconds-now)
                    wait=max(wait,max((r['retry_after_until'] or 0) for r in account)-now)
                if b.tokens_per_minute is not None:
                    if reserved>b.tokens_per_minute:raise QuotaStop('One reservation exceeds token-per-minute budget')
                    running=sum(r['charge_tokens'] for r in minute)
                    for row in sorted(minute,key=lambda r:r['timestamp']):
                        if running+reserved<=b.tokens_per_minute:break
                        wait=max(wait,row['timestamp']+60-now);running-=row['charge_tokens']
                if wait>0:
                    db.execute('ROLLBACK')
                else:
                    cur=db.execute('''INSERT INTO attempts(experiment,provider,model,quota_scope,case_id,unit,agent,kind,repair,
                     timestamp,status,reserved_tokens,charge_tokens,retry_reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                     (self.exp,provider,model_override or (self.model if kind=='completion' else None),self.scope,self.case,self.unit,self.agent,kind,int(repair),now,'started',reserved,reserved,retry_reason))
                    db.execute('COMMIT');return cur.lastrowid
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
            if wait>b.max_backoff_seconds:
                raise QuotaStop("Required cooldown exceeds bounded wait; resume after the cooldown")
            self.pause(wait)

    def pause(self,seconds):
        self.deadlines(seconds)
        # Short chunks support cancellation without holding the SQLite reservation lock.
        remaining=seconds
        while remaining>0:
            delay=min(remaining,30);self.sleep(delay);remaining-=delay
            self.deadlines()

    def finish(self,request_id,record,raw=None,validation_only=False):
        record=sanitize(record)
        db=self.ledger.db;usage=record.get('usage') or {}
        row=db.execute('SELECT * FROM attempts WHERE id=?',(request_id,)).fetchone()
        if validation_only:
            validation=record.get('validation')
            if not validation:return
            status=record.get('outcome','invalid_output')
            db.execute('UPDATE attempts SET status=?,validation=?,category=? WHERE id=?',
                       (status,json.dumps(sanitize(validation)),validation.get('category'),request_id))
            return
        charge=usage.get('total_tokens',row['reserved_tokens'])
        category=(record.get('diagnostic') or {}).get('category')
        db.execute('''UPDATE attempts SET status=?,category=?,charge_tokens=?,prompt_tokens=?,completion_tokens=?,total_tokens=?,latency_ms=?,
             raw_content=COALESCE(?,raw_content),validation=?,response_model=? WHERE id=?''',
             ('response_pending_validation' if record.get('response_received') and row['kind']=='completion' else record.get('outcome','provider_error'),category,charge,usage.get('prompt_tokens'),usage.get('completion_tokens'),usage.get('total_tokens'),
              record.get('latency_ms'),raw,json.dumps(sanitize(record.get('validation'))) if record.get('validation') else None,record.get('response_model'),request_id))
        retry_after=(record.get('diagnostic') or {}).get('retry_after_seconds')
        if retry_after is not None:
            db.execute('UPDATE attempts SET retry_after_until=? WHERE id=?',(self.clock()+retry_after,request_id))
        if record.get('response_received'):
            if row['kind']!='completion':db.execute('UPDATE experiments SET consecutive_failures=0 WHERE id=?',(self.exp,))
        else:
            db.execute('UPDATE experiments SET consecutive_failures=consecutive_failures+1 WHERE id=?',(self.exp,))
        state=self.ledger.experiment(self.exp)
        reason=None
        if category in ('authentication','quota','schema','unsupported_model','cloudflare_1010'):reason=category
        if state['consecutive_failures']>=self.budget.max_consecutive_failures:reason='consecutive_failures'
        observed=record.get('response_model')
        if observed:
            if state['response_model'] and observed!=state['response_model']:reason='response_model_changed'
            elif not state['response_model']:db.execute('UPDATE experiments SET response_model=? WHERE id=?',(observed,self.exp))
        if self.budget.max_total_tokens is not None and sum(r['charge_tokens'] for r in self.ledger.rows(self.exp))>self.budget.max_total_tokens:
            reason='reported_usage_exceeded_reservation_budget'
        if reason:db.execute('UPDATE experiments SET stop_reason=? WHERE id=?',(reason,self.exp))

    def structured_result(self,records):
        if not records:return
        last=records[-1]
        if last.get('outcome')=='valid':
            self.ledger.db.execute('UPDATE experiments SET consecutive_failures=0 WHERE id=?',(self.exp,))
        elif last.get('outcome')=='invalid_output':
            self.ledger.db.execute('UPDATE experiments SET consecutive_failures=consecutive_failures+1 WHERE id=?',(self.exp,))
            if self.ledger.experiment(self.exp)['consecutive_failures']>=self.budget.max_consecutive_failures:
                self.ledger.db.execute('UPDATE experiments SET stop_reason=? WHERE id=?',('consecutive_failures',self.exp))
