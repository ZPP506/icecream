# packaging/connector.spec
from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / 'connector_main.py')],
    pathex=[str(root)],
    binaries=[],
    datas=[
        (str(root / 'skills/file_ops'), 'skills/file_ops'),
        (str(root / 'skills/shell'), 'skills/shell'),
        (str(root / 'skills/reminders'), 'skills/reminders'),
        (str(root / 'skills/speech_writer'), 'skills/speech_writer'),
    ],
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops.auto',
        'uvicorn.loops.asyncio',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.http.h11_impl',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan.on',
        'fastapi',
        'pydantic_settings',
        'langchain_core.tools',
        'langchain_core.tools.structured',
        'langchain_openai',
        'skills.file_ops.skill',
        'skills.shell.skill',
        'skills.reminders.skill',
        'skills.speech_writer.skill',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='chatbot-connector',
    console=True,
    strip=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='chatbot-connector',
)
