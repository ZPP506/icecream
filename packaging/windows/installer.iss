[Setup]
AppName=ChatBot-Agent
AppVersion=1.0.0
DefaultDirName={autopf}\ChatBotAgent
DefaultGroupName=ChatBot-Agent
OutputBaseFilename=chatbot-agent-windows
OutputDir=..\..\dist
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\..\dist\chatbot-agent\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\ChatBot-Agent"; Filename: "{app}\chatbot-agent.exe"
Name: "{commondesktop}\ChatBot-Agent"; Filename: "{app}\chatbot-agent.exe"

[Run]
Filename: "{app}\chatbot-agent.exe"; Parameters: "--host 127.0.0.1 --port 8000"; \
  Flags: nowait postinstall runhidden; Description: "启动 ChatBot-Agent"
Filename: "{browserdoc}"; Parameters: "http://localhost:8000/ui/setup"; \
  Flags: postinstall shellexec; Description: "打开配置页面"
