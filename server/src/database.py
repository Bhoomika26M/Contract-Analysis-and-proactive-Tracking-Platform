import os
import sqlite3
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "contractiq.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate():
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(contracts)")
        existing = {row[1] for row in cur.fetchall()}
        columns = {
            "updated_by": "INTEGER",
            "reference_number": "TEXT DEFAULT ''",
            "approved_by": "INTEGER",
            "approved_by_name": "TEXT DEFAULT ''",
            "approved_by_role": "TEXT DEFAULT ''",
            "approved_at": "TEXT",
            "rejection_reason": "TEXT DEFAULT ''",
            "provider_name": "TEXT DEFAULT ''",
            "provider_email": "TEXT DEFAULT ''",
            "customer_name": "TEXT DEFAULT ''",
            "customer_email": "TEXT DEFAULT ''",
            "additional_parties": "TEXT DEFAULT ''",
            "payment_terms": "TEXT DEFAULT ''",
            "payment_frequency": "TEXT DEFAULT ''",
            "auto_renewal": "TEXT DEFAULT 'No'",
            "renewal_period": "TEXT DEFAULT ''",
            "renewal_notice_period": "TEXT DEFAULT ''",
            "termination_notice_period": "TEXT DEFAULT ''",
            "summary": "TEXT DEFAULT ''",
            "governing_law": "TEXT DEFAULT ''",
            "sla_uptime": "TEXT DEFAULT ''",
            "key_terms": "TEXT DEFAULT ''",
            "compliance_requirements": "TEXT DEFAULT ''",
        }
        for name, decl in columns.items():
            if name not in existing:
                cur.execute(f"ALTER TABLE contracts ADD COLUMN {name} {decl}")
        # migrate contract_documents
        cur.execute("PRAGMA table_info(contract_documents)")
        existing_docs = {row[1] for row in cur.fetchall()}
        doc_columns = {
            "file_size": "INTEGER DEFAULT 0",
            "status": "TEXT DEFAULT 'uploaded'",
        }
        for name, decl in doc_columns.items():
            if name not in existing_docs:
                cur.execute(f"ALTER TABLE contract_documents ADD COLUMN {name} {decl}")
        # migrate audit_logs
        cur.execute("PRAGMA table_info(audit_logs)")
        existing_audit = {row[1] for row in cur.fetchall()}
        if "contract_id" not in existing_audit:
            cur.execute("ALTER TABLE audit_logs ADD COLUMN contract_id INTEGER")
        try:
            cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email_nocase ON users (lower(email))")
        except Exception:
            pass
        # Normalize contract statuses to workflow values without deleting records
        try:
            cur.execute("UPDATE contracts SET status='Draft' WHERE lower(status) IN ('draft')")
            cur.execute("UPDATE contracts SET status='Under Review' WHERE lower(status) IN ('pending','pending approval','pending_review','pending review','under review','under_review')")
            cur.execute("UPDATE contracts SET status='Active' WHERE lower(status) IN ('active','approved')")
            cur.execute("UPDATE contracts SET status='Rejected' WHERE lower(status) IN ('rejected')")
        except Exception:
            pass
        conn.commit()
        conn.close()
    except Exception:
        pass
