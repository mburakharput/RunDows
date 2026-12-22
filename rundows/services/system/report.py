"""Read-only system report."""

import os
import platform
import shutil
import sys
from datetime import datetime
from pathlib import Path


def system_report():
    return {'date': datetime.now().astimezone().isoformat(), 'system': platform.system(),
            'release': platform.release(), 'version': platform.version(),
            'machine': platform.machine(), 'processor': platform.processor(),
            'python': platform.python_version(),
            'disks': [{'path': str(p), 'total': shutil.disk_usage(p).total,
                       'free': shutil.disk_usage(p).free}
                      for p in ([Path(os.getenv('SystemDrive', 'C:') + '/')] if sys.platform == 'win32' else [Path.home()])]}
