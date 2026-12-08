#!/usr/bin/env python3
import argparse, json, sqlite3
from pathlib import Path
DB=Path.home()/'.config/arcanexus/arcanexus_receivables_v2.sqlite3'
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--json',action='store_true')
    a=p.parse_args()
    con=sqlite3.connect('file:'+str(DB)+'?mode=ro',uri=True)
    con.row_factory=sqlite3.Row
    rows=[dict(r) for r in con.execute('SELECT * FROM receivables_ledger ORDER BY category,work_id')]
    counts={}
    totals={'strictly_owed_unpaid_usd':0.0,'invoiced_on_hold_usd':0.0,'settled_fiat_receipts_usd':0.0,'pending_non_b2b_pipeline_usd':0.0,'b2b_pipeline_usd':0.0}
    for r in rows:
        s=r['ar_state']; counts[s]=counts.get(s,0)+1
        unpaid=max(0.0,float(r['approved_owed_usd'])-float(r['paid_settled_usd']))
        if s in ('APPROVED_OWED','INVOICED_HOLD'): totals['strictly_owed_unpaid_usd']+=unpaid
        if s=='INVOICED_HOLD': totals['invoiced_on_hold_usd']+=unpaid
        if s=='SETTLED_PAID': totals['settled_fiat_receipts_usd']+=float(r['paid_settled_usd'])
        if s=='SUBMITTED_PENDING':
            key='b2b_pipeline_usd' if r['category']=='B2B_PILOT_PROPOSAL' else 'pending_non_b2b_pipeline_usd'
            totals[key]+=float(r['pipeline_amount_usd'])
    snap={'database':str(DB),'records':len(rows),'state_counts':counts,'totals':{k:round(v,2) for k,v in totals.items()},'verified_earned_work_revenue_usd':0.0,'note':'Legacy $5 receipt is a personal transfer, not work revenue; all pending values are estimates.'}
    if a.json: print(json.dumps({'summary':snap,'items':rows},indent=2))
    else:
        print('ARCANEXUS | ONE-STATE RECEIVABLES')
        print('Database:',DB)
        print('Records:',len(rows),'| States:',counts)
        print('Strictly owed: USD ' + format(totals['strictly_owed_unpaid_usd'],',.2f'))
        print('Invoiced / hold: USD ' + format(totals['invoiced_on_hold_usd'],',.2f'))
        print('Pending non-B2B pipeline: USD ' + format(totals['pending_non_b2b_pipeline_usd'],',.2f'))
        print('B2B proposals: USD ' + format(totals['b2b_pipeline_usd'],',.2f'))
        print('Verified earned work revenue: USD 0.00')
        print('\nITEMS')
        for r in rows:
            if r['category']!='B2B_PILOT_PROPOSAL':
                print('{} | {} | USD {:.2f} | {}'.format(r['work_id'],r['ar_state'],r['pipeline_amount_usd'],r['title'][:95]))
    con.close()
if __name__=='__main__': main()
