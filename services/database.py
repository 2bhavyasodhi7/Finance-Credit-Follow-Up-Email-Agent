"""SQLite database -- handles invoice storage, audit trail, and CSV ingestion."""

import sqlite3
import hashlib
import json
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Optional
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config
from models.schemas import InvoiceRecord, AuditEntry, SendStatus, EscalationStage


class DatabaseManager:

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or config.DB_PATH
        self._init_tables()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_tables(self):
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS invoices (
                    invoice_no TEXT PRIMARY KEY,
                    client_name TEXT NOT NULL,
                    contact_person TEXT NOT NULL,
                    client_email TEXT NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT DEFAULT 'INR',
                    due_date TEXT NOT NULL,
                    follow_up_count INTEGER DEFAULT 0,
                    payment_link TEXT DEFAULT '',
                    phone TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    status TEXT DEFAULT 'pending',
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS audit_trail (
                    log_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    invoice_number TEXT NOT NULL,
                    client_name TEXT NOT NULL,
                    client_email TEXT NOT NULL,
                    days_overdue_at_send INTEGER NOT NULL,
                    escalation_stage INTEGER NOT NULL,
                    tone_applied TEXT NOT NULL,
                    email_subject TEXT DEFAULT '',
                    email_body_hash TEXT DEFAULT '',
                    send_status TEXT NOT NULL,
                    llm_confidence_score REAL DEFAULT 0.0,
                    error_message TEXT DEFAULT '',
                    FOREIGN KEY (invoice_number) REFERENCES invoices(invoice_no)
                );

                CREATE INDEX IF NOT EXISTS idx_audit_invoice 
                    ON audit_trail(invoice_number);
                CREATE INDEX IF NOT EXISTS idx_audit_timestamp 
                    ON audit_trail(timestamp);
                CREATE INDEX IF NOT EXISTS idx_audit_status 
                    ON audit_trail(send_status);
            """)
            conn.commit()
        finally:
            conn.close()

    def ingest_csv(self, csv_path: Optional[Path] = None) -> int:
        """Load invoice records from CSV into the database. Returns count of records."""
        csv_path = csv_path or config.SAMPLE_CSV_PATH
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        df = pd.read_csv(str(csv_path))
        conn = self._get_conn()
        count = 0
        try:
            for _, row in df.iterrows():
                conn.execute("""
                    INSERT OR REPLACE INTO invoices 
                    (invoice_no, client_name, contact_person, client_email, 
                     amount, currency, due_date, follow_up_count, 
                     payment_link, phone, notes, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """, (
                    row['invoice_no'], row['client_name'], row['contact_person'],
                    row['client_email'], float(row['amount']), row.get('currency', 'INR'),
                    row['due_date'], int(row.get('follow_up_count', 0)),
                    row.get('payment_link', ''), row.get('phone', ''),
                    row.get('notes', '')
                ))
                count += 1
            conn.commit()
        finally:
            conn.close()
        return count

    def get_all_invoices(self) -> list[InvoiceRecord]:
        conn = self._get_conn()
        try:
            rows = conn.execute("SELECT * FROM invoices ORDER BY due_date ASC").fetchall()
            return [self._row_to_invoice(row) for row in rows]
        finally:
            conn.close()

    def get_overdue_invoices(self) -> list[InvoiceRecord]:
        today = date.today().isoformat()
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM invoices WHERE due_date < ? AND status = 'pending' ORDER BY due_date ASC",
                (today,)
            ).fetchall()
            return [self._row_to_invoice(row) for row in rows]
        finally:
            conn.close()

    def _row_to_invoice(self, row: sqlite3.Row) -> InvoiceRecord:
        return InvoiceRecord(
            invoice_no=row['invoice_no'],
            client_name=row['client_name'],
            contact_person=row['contact_person'],
            client_email=row['client_email'],
            amount=row['amount'],
            currency=row['currency'],
            due_date=date.fromisoformat(row['due_date']),
            follow_up_count=row['follow_up_count'],
            payment_link=row['payment_link'] or '',
            phone=row['phone'] or '',
            notes=row['notes'] or '',
        )

    def log_email(self, entry: AuditEntry) -> str:
        """Log an email action to the audit trail. Returns log_id."""
        conn = self._get_conn()
        try:
            conn.execute("""
                INSERT INTO audit_trail 
                (log_id, timestamp, invoice_number, client_name, client_email,
                 days_overdue_at_send, escalation_stage, tone_applied,
                 email_subject, email_body_hash, send_status,
                 llm_confidence_score, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                entry.log_id, entry.timestamp.isoformat(),
                entry.invoice_number, entry.client_name, entry.client_email,
                entry.days_overdue_at_send, entry.escalation_stage,
                entry.tone_applied, entry.email_subject,
                entry.email_body_hash, entry.send_status.value,
                entry.llm_confidence_score, entry.error_message
            ))
            conn.execute("""
                UPDATE invoices SET follow_up_count = follow_up_count + 1,
                updated_at = datetime('now')
                WHERE invoice_no = ?
            """, (entry.invoice_number,))
            conn.commit()
        finally:
            conn.close()

        self._append_json_log(entry)
        return entry.log_id

    def flag_for_review(self, invoice_no: str) -> None:
        """Mark an invoice as flagged for legal review (Stage 5)."""
        conn = self._get_conn()
        try:
            conn.execute(
                "UPDATE invoices SET status = 'flagged_legal' WHERE invoice_no = ?",
                (invoice_no,)
            )
            conn.commit()
        finally:
            conn.close()

    def get_audit_trail(self, invoice_no: Optional[str] = None) -> list[dict]:
        conn = self._get_conn()
        try:
            if invoice_no:
                rows = conn.execute(
                    "SELECT * FROM audit_trail WHERE invoice_number = ? ORDER BY timestamp DESC",
                    (invoice_no,)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_trail ORDER BY timestamp DESC"
                ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_dashboard_stats(self) -> dict:
        conn = self._get_conn()
        try:
            total = conn.execute("SELECT COUNT(*) as c FROM invoices").fetchone()['c']
            total_ar = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) as s FROM invoices WHERE status = 'pending'"
            ).fetchone()['s']
            flagged = conn.execute(
                "SELECT COUNT(*) as c FROM invoices WHERE status = 'flagged_legal'"
            ).fetchone()['c']
            emails_sent = conn.execute(
                "SELECT COUNT(*) as c FROM audit_trail WHERE send_status IN ('Sent', 'Dry-Run')"
            ).fetchone()['c']
            return {
                'total_invoices': total,
                'total_outstanding_ar': total_ar,
                'flagged_for_legal': flagged,
                'emails_sent': emails_sent,
            }
        finally:
            conn.close()

    def _append_json_log(self, entry: AuditEntry):
        """Backup audit entry to JSON file."""
        log_path = config.AUDIT_LOG_PATH
        try:
            if log_path.exists():
                with open(log_path, 'r') as f:
                    logs = json.load(f)
            else:
                logs = []

            log_data = entry.model_dump()
            log_data['timestamp'] = entry.timestamp.isoformat()
            log_data['send_status'] = entry.send_status.value
            logs.append(log_data)

            with open(log_path, 'w') as f:
                json.dump(logs, f, indent=2, default=str)
        except Exception:
            pass

    @staticmethod
    def compute_body_hash(body_text: str) -> str:
        return hashlib.sha256(body_text.encode('utf-8')).hexdigest()
