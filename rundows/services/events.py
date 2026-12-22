"""RunDows event and install-history logging."""

import json
from datetime import datetime
from pathlib import Path

from rundows.core.paths import USER_DIR


def save_event(typ, status, detail):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    with (USER_DIR / 'events.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps({'date': datetime.now().astimezone().isoformat(), 'type': typ, 'status': status, 'detail': detail}, ensure_ascii=False) + '\n')


def load_events():
    out = []
    for name in ('events.jsonl', 'install-history.jsonl'):
        p = USER_DIR / name
        if not p.exists():
            continue
        for line in p.read_text(encoding='utf-8', errors='replace').splitlines()[-300:]:
            try:
                x = json.loads(line)
                if name.startswith('install'):
                    x = {'date': x.get('date'), 'type': x.get('type'),
                         'detail': ', '.join(x.get('packages', [])),
                         'status': f"{x.get('success', 0)} başarılı / {x.get('failure', 0)} başarısız"}
                out.append(x)
            except (ValueError, TypeError):
                pass
    return sorted(out, key=lambda x: x.get('date', ''), reverse=True)[:300]
