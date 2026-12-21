# Не даёт ноутбуку уснуть, пока открыт RENDER-WATCH. Настройки Windows не меняет.
$k = Add-Type -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);' -Name Power -Namespace Wach -PassThru
$k::SetThreadExecutionState([uint32]"0x80000001") | Out-Null
$lebt = Join-Path $PSScriptRoot 'queue\lebt.txt'
$still = 0
while ($still -lt 6) {   # 3 минуты нет ни Blender, ни живого окна очереди: отпускаем
  Start-Sleep -Seconds 30
  $frisch = (Test-Path $lebt) -and ((Get-Item $lebt).LastWriteTime -gt (Get-Date).AddMinutes(-1))
  if ($frisch -or (Get-Process blender -ErrorAction SilentlyContinue)) { $still = 0 } else { $still++ }
}
