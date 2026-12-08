# ArcaneXus Accounts Receivable — One State

Writable ledger: ~/.config/arcanexus/arcanexus_receivables_v2.sqlite3
Read-only replication snapshot: ~/ArcaneXus/07_Revenue/AR_ONE_STATE.json
Recovered master workbook/report: ~/ArcaneXus/07_Revenue/recovered_from_drive/

SUBMITTED_PENDING = estimate only, not owed money.
APPROVED_OWED = external acceptance/merge and amount confirmed.
INVOICED_HOLD = invoice issued, awaiting settlement.
SETTLED_PAID = payment evidence recorded.
DECLINED_CLOSED = closed/rejected, excluded from active pipeline.

Internal T7/test receipts prove internal execution only. They do not prove third-party acceptance or payment.

XCover is the current writable node. Other devices consume the JSON snapshot read-only until a single-writer lease and conflict-safe sync are restored. No destructive sync is used.
