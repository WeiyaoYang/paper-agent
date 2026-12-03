"""Desktop launcher run by the project's pythonw.exe; runtime data stays inside the project folder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
try:
    from paper_agent.app.desktop import main

    main()
except Exception:
    import ctypes
    import traceback

    log = Path(__file__).resolve().parent / "tmp/startup-error.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(traceback.format_exc(), encoding="utf-8")
    ctypes.windll.user32.MessageBoxW(
        None,
        "工作台启动失败，错误详情已保存到 tmp/startup-error.log。请确认已运行 scripts/install.ps1。",
        "Agent 工作台",
        16,
    )
