"""Pure helpers for RunDows event history."""
import csv
from pathlib import Path

def filter_events(events, query='', state=0):
    query=str(query).strip().casefold()
    result=[]
    for entry in events:
        status=str(entry.get('status') or '').casefold()
        if state==1 and not any(x in status for x in ('başar', 'tamam', 'kayded', 'kuruldu', 'kontrol', 'yedek', 'eklendi')):continue
        if state==2 and not any(x in status for x in ('başarısız','hata','iptal','error','failed')):continue
        if query and query not in ' '.join(str(entry.get(k) or '') for k in ('date','type','detail','status')).casefold():continue
        result.append(entry)
    return result

def export_events_csv(path, events):
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['Tarih','İşlem','Ayrıntı','Sonuç'])
        for e in events:writer.writerow([str(e.get(k) or '') for k in ('date','type','detail','status')])
