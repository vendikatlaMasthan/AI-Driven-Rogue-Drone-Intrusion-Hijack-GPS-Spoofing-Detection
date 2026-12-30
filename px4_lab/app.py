import os
from pathlib import Path

from backend.app.main import create_app

app = create_app(px4_dir=Path("flights"), replay=os.environ.get("DRONESOC_ULOG"))
