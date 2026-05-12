$ErrorActionPreference = "Stop"

param(
  [string]$EnvPath = ".\.env"
)

function Get-EnvMap {
  param([string]$Path)
  $map = @{}
  if (Test-Path $Path) {
    Get-Content -Path $Path -Encoding UTF8 | ForEach-Object {
      if ($_ -match "^\s*#") { return }
      if ($_ -match "^\s*$") { return }
      $parts = $_.Split("=", 2)
      if ($parts.Count -eq 2) {
        $map[$parts[0].Trim()] = $parts[1]
      }
    }
  }
  return $map
}

function Save-EnvMap {
  param(
    [string]$Path,
    [hashtable]$Map
  )
  $order = @(
    "CONNECTOR_WS_URL",
    "CONNECTOR_API_BASE_URL",
    "CONNECTOR_ID",
    "CONNECTOR_TOKEN",
    "LOG_LEVEL"
  )
  $lines = New-Object System.Collections.Generic.List[string]
  foreach ($k in $order) {
    if ($Map.ContainsKey($k)) {
      $lines.Add("$k=$($Map[$k])")
    }
  }
  foreach ($k in $Map.Keys) {
    if ($order -notcontains $k) {
      $lines.Add("$k=$($Map[$k])")
    }
  }
  Set-Content -Path $Path -Value $lines -Encoding UTF8
}

function Ensure-ApiBase {
  param([hashtable]$Map)
  if ($Map.ContainsKey("CONNECTOR_API_BASE_URL") -and -not [string]::IsNullOrWhiteSpace($Map["CONNECTOR_API_BASE_URL"])) {
    return
  }
  $wsUrl = $Map["CONNECTOR_WS_URL"]
  if ([string]::IsNullOrWhiteSpace($wsUrl)) {
    $Map["CONNECTOR_API_BASE_URL"] = "http://127.0.0.1:8000"
    return
  }
  $uri = [System.Uri]$wsUrl
  $scheme = if ($uri.Scheme -eq "wss") { "https" } else { "http" }
  $portPart = ""
  if (-not $uri.IsDefaultPort) {
    $portPart = ":$($uri.Port)"
  }
  $Map["CONNECTOR_API_BASE_URL"] = "${scheme}://$($uri.Host)$portPart"
}

$envMap = Get-EnvMap -Path $EnvPath
if (-not $envMap.ContainsKey("CONNECTOR_WS_URL") -or [string]::IsNullOrWhiteSpace($envMap["CONNECTOR_WS_URL"])) {
  $envMap["CONNECTOR_WS_URL"] = "ws://127.0.0.1:8000/ws/connector"
}
if (-not $envMap.ContainsKey("LOG_LEVEL") -or [string]::IsNullOrWhiteSpace($envMap["LOG_LEVEL"])) {
  $envMap["LOG_LEVEL"] = "INFO"
}

Ensure-ApiBase -Map $envMap

$hasConnectorId = $envMap.ContainsKey("CONNECTOR_ID") -and -not [string]::IsNullOrWhiteSpace($envMap["CONNECTOR_ID"])
$hasConnectorToken = $envMap.ContainsKey("CONNECTOR_TOKEN") -and -not [string]::IsNullOrWhiteSpace($envMap["CONNECTOR_TOKEN"])

if (-not ($hasConnectorId -and $hasConnectorToken)) {
  $apiBase = $envMap["CONNECTOR_API_BASE_URL"].TrimEnd("/")
  $registerUrl = "$apiBase/connector/devices/register"
  $body = @{ label = "windows-installer" } | ConvertTo-Json
  $resp = Invoke-RestMethod -Method Post -Uri $registerUrl -ContentType "application/json" -Body $body
  if (-not $resp.connector_id -or -not $resp.token) {
    throw "register response missing connector_id or token"
  }
  $envMap["CONNECTOR_ID"] = [string]$resp.connector_id
  $envMap["CONNECTOR_TOKEN"] = [string]$resp.token
}

Save-EnvMap -Path $EnvPath -Map $envMap
