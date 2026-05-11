"""Quick verification test."""
import sys
sys.path.insert(0, '.')

from models.schemas import InvoiceRecord, EscalationStage, EmailOutput
from models.escalation import get_escalation_stage, get_tone_config
from services.database import DatabaseManager

print('All imports successful')

db = DatabaseManager()
count = db.ingest_csv()
print(f'Ingested {count} records')

overdue = db.get_overdue_invoices()
print(f'Found {len(overdue)} overdue invoices')

for inv in overdue[:5]:
    print(f'  {inv.invoice_no}: {inv.days_overdue}d overdue -> {inv.escalation_stage.value} (Stage {inv.stage_number})')

stats = db.get_dashboard_stats()
print(f'\nDashboard Stats:')
print(f'  Total Outstanding AR: INR {stats["total_outstanding_ar"]:,.0f}')
print(f'  Emails Sent: {stats["emails_sent"]}')
print(f'  Flagged for Legal: {stats["flagged_for_legal"]}')

print('\nAll tests passed!')
