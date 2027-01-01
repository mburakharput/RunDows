"""Pure helpers for RunDows event history."""
import csv
from pathlib import Path

FAILURE_WORDS=('başarısız','hata','iptal','error','failed','durduruldu')
SUCCESS_WORDS=('başarılı','tamamlandı','kaydedildi','kuruldu','kontrol edildi','yedeklendi','eklendi','scanned','completed','success')

def event_outcome(status):
    """Classify failures first: 'başarısız' contains the text 'başar'."""
    value=str(status or '').casefold()
    if any(word in value for word in FAILURE_WORDS):
        return 'failure'
    if any(word in value for word in SUCCESS_WORDS):
        return 'success'
    return 'other'

def filter_events(events, query='', state=0):
    query=str(query).strip().casefold()
    result=[]
    for entry in events:
        outcome=event_outcome(entry.get('status'))
        if state==1 and outcome!='success':continue
        if state==2 and outcome!='failure':continue
        if query and query not in ' '.join(str(entry.get(k) or '') for k in ('date','type','detail','status')).casefold():continue
        result.append(entry)
    return result

def _csv_cell(value):
    """Neutralize spreadsheet formula injection when exporting history to CSV."""
    text = str(value or '')
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text

def export_events_csv(path, events):
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['Tarih','İşlem','Ayrıntı','Sonuç'])
        for e in events:writer.writerow([_csv_cell(e.get(k)) for k in ('date','type','detail','status')])
