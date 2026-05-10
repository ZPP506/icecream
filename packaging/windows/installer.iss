[Setup]
AppName=ChatBot-Connector
AppVersion=1.0.0
DefaultDirName={autopf}\ChatBotConnector
DefaultGroupName=ChatBot-Connector
OutputBaseFilename=chatbot-connector-windows
OutputDir=..\..\dist
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: "startup"; Description: "登录 Windows 时自动启动 Local Connector（后台）"; GroupDescription: "附加选项:"; Flags: checkedonce

[Files]
Source: "..\..\dist\chatbot-connector\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "run-connector.cmd"; DestDir: "{app}"; Flags: ignoreversion

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "ChatBotConnector"; ValueData: """{app}\run-connector.cmd"""; Flags: uninsdeletevalue; Tasks: startup

[Icons]
Name: "{group}\ChatBot-Connector"; Filename: "{app}\run-connector.cmd"
Name: "{commondesktop}\ChatBot-Connector"; Filename: "{app}\run-connector.cmd"

[Run]
Filename: "{app}\run-connector.cmd"; Flags: nowait postinstall runhidden; Description: "启动 ChatBot-Connector"
Filename: "{browserdoc}"; Parameters: "https://<your-domain>/ui/install"; \
  Flags: postinstall shellexec; Description: "打开连接页面"
