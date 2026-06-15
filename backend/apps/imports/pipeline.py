"""
CSV Import ETL Pipeline.
Reference: AI_CONTEXT.md Section 10.2 (Pipeline Steps), Section 14 (Detector Pattern)

Steps: Upload → Parse → Normalize → Validate/Detect → Surface → Approve → Persist → Report
"""
import csv
import io
from decimal import Decimal
from datetime import date
from django.db import transaction
from django.utils import timezone

from apps.users.models import User
from apps.groups.models import GroupMembership
from apps.expenses.models import Expense, ExpenseParticipant, ExchangeRate
from apps.expenses.services import calculate_splits
from apps.settlements.models import Settlement
from .models import ImportJob, ImportAnomaly
from .normalizers import normalize_amount, normalize_date, normalize_name, fuzzy_match_user
from . import anomaly_detectors as detectors


# ── Step 2: Parse CSV ────────────────────────────────────────────────────────

def parse_csv(file_content):
    """
    Parse CSV using Python csv module (not pandas — Section 10.2).
    Auto-detects delimiter (tab or comma).
    Returns list of row dicts.
    """
    text = file_content if isinstance(file_content, str) else file_content.decode('utf-8')

    # Detect delimiter
    dialect = csv.Sniffer().sniff(text[:2000], delimiters=',\t|;')
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)

    rows = []
    for row in reader:
        # Strip whitespace from keys and values
        cleaned = {}
        for key, value in row.items():
            clean_key = (key or '').strip().lower().replace(' ', '_')
            cleaned[clean_key] = (value or '').strip()
        rows.append(cleaned)

    return rows


# ── Step 4: Run All Detectors ────────────────────────────────────────────────

def run_detection(rows, group_id):
    """
    Run all anomaly detectors against parsed rows.
    Reference: Section 14 — pipeline calls all detectors.

    Returns list of anomaly dicts.
    """
    anomalies = []

    # Load known users and memberships for this group
    known_users = list(User.objects.all())
    memberships = GroupMembership.objects.filter(group_id=group_id).select_related('user')
    memberships_by_name = {m.user.name.lower(): m for m in memberships}

    # Multi-row detectors
    anomalies.extend(detectors.detect_duplicates(rows))
    anomalies.extend(detectors.detect_conflicting_duplicates(rows))

    # Per-row detectors
    for i, row in enumerate(rows):
        # Parse date for membership checks
        parsed_date, date_status, _ = normalize_date(row.get('date'))

        checks = [
            detectors.detect_settlement_disguised(row, i),
            detectors.detect_negative_amount(row, i),
            detectors.detect_ambiguous_date(row, i),
            detectors.detect_unparseable_date(row, i),
            detectors.detect_missing_paid_by(row, i),
            detectors.detect_currency_missing(row, i),
            detectors.detect_currency_mismatch(row, i),
            detectors.detect_amount_formatting(row, i),
            detectors.detect_split_mismatch(row, i),
            detectors.detect_zero_amount(row, i),
            detectors.detect_settlement_keyword(row, i),
        ]
        anomalies.extend(a for a in checks if a is not None)

        # Unknown user detection (returns a list)
        user_anomalies = detectors.detect_unknown_user(row, i, known_users)
        anomalies.extend(user_anomalies)

        # Membership conflict (returns a list, needs parsed date)
        if parsed_date:
            membership_anomalies = detectors.detect_membership_conflict(
                row, i, memberships_by_name, parsed_date
            )
            anomalies.extend(membership_anomalies)

    return anomalies


# ── Full Pipeline: Upload → Parse → Detect → Surface ────────────────────────

def process_upload(import_job, file_content):
    """
    Steps 1-5: Parse CSV, detect anomalies, create ImportAnomaly records.
    Sets ImportJob status to 'needs_review' or 'completed'.
    """
    import_job.status = 'processing'
    import_job.started_at = timezone.now()
    import_job.save()

    try:
        # Step 2: Parse
        rows = parse_csv(file_content)
        import_job.total_rows = len(rows)
        import_job.raw_rows = rows
        import_job.save()

        # Step 4: Detect anomalies
        anomaly_dicts = run_detection(rows, import_job.group_id)

        # Step 5: Create ImportAnomaly records
        for anomaly_data in anomaly_dicts:
            ImportAnomaly.objects.create(
                import_job=import_job,
                row_number=anomaly_data['row_number'],
                severity=anomaly_data['severity'],
                anomaly_type=anomaly_data['anomaly_type'],
                raw_row=anomaly_data['raw_row'],
                suggested_action=anomaly_data['suggested_action'],
                details=anomaly_data.get('details', {}),
            )

        import_job.anomaly_count = len(anomaly_dicts)

        if anomaly_dicts:
            import_job.status = 'needs_review'
        else:
            import_job.status = 'completed'

        import_job.save()

    except Exception as e:
        import_job.status = 'failed'
        import_job.report_data = {'error': str(e)}
        import_job.save()
        raise


# ── Step 7: Execute Import (after anomaly approval) ─────────────────────────

def execute_import(import_job):
    """
    Persist approved rows as Expenses or Settlements.
    Only runs after all anomalies are resolved.
    """
    # Check all anomalies are resolved
    pending = import_job.anomalies.filter(status='pending').count()
    if pending > 0:
        raise ValueError(f'{pending} anomalies still pending review.')

    # Get the original CSV rows (stored in anomaly raw_rows or re-parse)
    # For rejected anomalies, skip those rows
    rejected_rows = set(
        import_job.anomalies.filter(status='rejected').values_list('row_number', flat=True)
    )
    settlement_rows = set(
        import_job.anomalies.filter(
            approved_action='convert_to_settlement'
        ).values_list('row_number', flat=True)
    )

    # Map edited/approved anomalies by row_number
    anomaly_map = {}
    for anomaly in import_job.anomalies.filter(status__in=['approved', 'edited']):
        anomaly_map[anomaly.row_number] = anomaly

    known_users = {u.name.lower(): u for u in User.objects.all()}
    memberships = GroupMembership.objects.filter(
        group_id=import_job.group_id
    ).select_related('user')
    memberships_by_name = {m.user.name.lower(): m for m in memberships}

    # Get exchange rate for USD
    try:
        fx_rate = ExchangeRate.objects.filter(
            from_currency='USD', to_currency='INR'
        ).order_by('-effective_date').first()
        usd_rate = fx_rate.rate if fx_rate else Decimal('86.75')
    except ExchangeRate.DoesNotExist:
        usd_rate = Decimal('86.75')

    imported = 0
    settlements_converted = 0
    rejected = len(rejected_rows)

    with transaction.atomic():
        for i, row in enumerate(import_job.raw_rows):
            row_num = i + 1

            if row_num in rejected_rows:
                continue

            # If there's an approved/edited anomaly for this row, use its potentially updated raw_row
            if row_num in anomaly_map:
                row = anomaly_map[row_num].raw_row

            if row_num in settlement_rows:
                # Convert to settlement
                _create_settlement_from_row(row, import_job, known_users, usd_rate)
                settlements_converted += 1
            else:
                _create_expense_from_row(
                    row, import_job, known_users, memberships_by_name, usd_rate
                )
                imported += 1

        import_job.imported_count = imported
        import_job.rejected_count = rejected
        import_job.status = 'completed'
        import_job.completed_at = timezone.now()
        import_job.save()

    # Step 8: Generate report
    generate_report(import_job, settlements_converted)


def _create_expense_from_row(row, import_job, known_users, memberships_by_name, usd_rate):
    """Create an Expense + ExpenseParticipants from a CSV row."""
    from .normalizers import normalize_amount, normalize_date

    # Parse date
    parsed_date, _, _ = normalize_date(row.get('date'))
    if not parsed_date:
        return  # skip unparseable

    # Parse amount and currency
    amt, _, _ = normalize_amount(row.get('amount'))
    if not amt or amt <= 0:
        return

    currency = (row.get('currency') or 'INR').strip().upper()
    original_amount = None
    exchange_rate = None
    total_amount = amt

    if currency == 'USD':
        original_amount = amt
        exchange_rate = usd_rate
        total_amount = (amt * usd_rate).quantize(Decimal('0.01'))

    # Resolve payer
    payer_name = (row.get('paid_by') or '').strip().lower()
    payer = known_users.get(payer_name)
    if not payer:
        return

    # Resolve participants
    participants_str = row.get('split_with') or ''
    participant_names = [p.strip().lower() for p in participants_str.split(';') if p.strip()]
    participant_users = [known_users[n] for n in participant_names if n in known_users]

    if not participant_users:
        return

    # Determine split type
    split_type = (row.get('split_type') or 'equal').strip().lower()
    if split_type not in ('equal', 'unequal', 'percentage', 'share'):
        split_type = 'equal'

    # Create expense
    expense = Expense.objects.create(
        group=import_job.group,
        description=(row.get('description') or 'Imported expense').strip(),
        paid_by=payer,
        total_amount=total_amount,
        original_amount=original_amount,
        original_currency=currency,
        exchange_rate=exchange_rate,
        split_type=split_type,
        expense_date=parsed_date,
        notes=(row.get('notes') or '').strip(),
        imported_from=import_job,
        created_by=import_job.uploaded_by,
    )

    # Calculate splits
    participant_ids = [u.id for u in participant_users]
    split_details = (row.get('split_details') or '').strip()

    try:
        if split_type == 'equal' or not split_details:
            splits = calculate_splits(total_amount, 'equal', participant_ids, payer_id=payer.id)
        elif split_type in ('unequal', 'percentage', 'share'):
            split_data = _parse_split_details(split_details, split_type, known_users)
            if split_data:
                splits = calculate_splits(
                    total_amount, split_type, split_data=split_data, payer_id=payer.id
                )
            else:
                splits = calculate_splits(
                    total_amount, 'equal', participant_ids, payer_id=payer.id
                )
        else:
            splits = calculate_splits(total_amount, 'equal', participant_ids, payer_id=payer.id)
    except (ValueError, ZeroDivisionError):
        splits = calculate_splits(total_amount, 'equal', participant_ids, payer_id=payer.id)

    for user_id, calc_amount in splits:
        ExpenseParticipant.objects.create(
            expense=expense,
            user_id=user_id,
            calculated_amount=calc_amount,
        )


def _create_settlement_from_row(row, import_job, known_users, usd_rate):
    """Create a Settlement from a row identified as a settlement."""
    from .normalizers import normalize_amount, normalize_date

    parsed_date, _, _ = normalize_date(row.get('date'))
    if not parsed_date:
        return

    amt, _, _ = normalize_amount(row.get('amount'))
    if not amt or amt <= 0:
        amt = abs(amt) if amt else Decimal('0')

    currency = (row.get('currency') or 'INR').strip().upper()
    if currency == 'USD':
        amt = (amt * usd_rate).quantize(Decimal('0.01'))

    payer_name = (row.get('paid_by') or '').strip().lower()
    payer = known_users.get(payer_name)
    if not payer:
        return

    # Get the recipient from participants
    participants_str = row.get('split_with') or ''
    participant_names = [p.strip().lower() for p in participants_str.split(';') if p.strip()]
    # Recipient is the participant that isn't the payer
    recipients = [known_users[n] for n in participant_names if n in known_users and n != payer_name]
    if not recipients:
        return

    Settlement.objects.create(
        group=import_job.group,
        paid_by=payer,
        paid_to=recipients[0],
        amount=amt,
        settled_at=parsed_date,
        notes=(row.get('notes') or '').strip(),
        imported_from=import_job,
        created_by=import_job.uploaded_by,
    )


def _parse_split_details(details_str, split_type, known_users):
    """Parse split_details string into {user_id: value} dict."""
    import re

    if not details_str:
        return None

    parts = [p.strip() for p in details_str.split(';') if p.strip()]
    result = {}

    for part in parts:
        # Try "Name 400" or "Name 30%" or "Name 2"
        match = re.match(r'^(.+?)\s+([\d.]+)%?$', part.strip())
        if match:
            name = match.group(1).strip().lower()
            value = Decimal(match.group(2))
            user = known_users.get(name)
            if user:
                result[user.id] = value

    return result if result else None


# ── Step 8: Generate Report ──────────────────────────────────────────────────

def generate_report(import_job, settlements_converted=0):
    """
    Section 10.5: Generate import report as JSONB.
    """
    anomalies = import_job.anomalies.all()

    severity_counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
    anomaly_details = []

    for a in anomalies:
        severity_counts[a.severity] = severity_counts.get(a.severity, 0) + 1
        anomaly_details.append({
            'row_number': a.row_number,
            'type': a.anomaly_type,
            'severity': a.severity,
            'description': a.raw_row.get('description', ''),
            'suggested_action': a.suggested_action,
            'approved_action': a.approved_action,
            'status': a.status,
            'resolved_by': a.resolved_by.name if a.resolved_by else None,
        })

    report = {
        'import_job_id': str(import_job.id),
        'file_name': import_job.file_name,
        'imported_at': import_job.completed_at.isoformat() if import_job.completed_at else None,
        'total_rows': import_job.total_rows,
        'imported': import_job.imported_count,
        'converted_to_settlements': settlements_converted,
        'rejected': import_job.rejected_count,
        'anomalies_detected': import_job.anomaly_count,
        'anomalies_by_severity': severity_counts,
        'anomalies': anomaly_details,
    }

    import_job.report_data = report
    import_job.save()

    return report
