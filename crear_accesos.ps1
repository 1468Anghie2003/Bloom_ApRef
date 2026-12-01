# Crea el acceso directo de Bloom en el escritorio y en Inicio de Windows.
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
# Quita el acceso de la version anterior y detiene su servidor si sigue encendido
$viejo = Join-Path ([Environment]::GetFolderPath("Startup")) "Bloom servidor.lnk"
if (Test-Path $viejo) { Remove-Item $viejo -Force; Write-Host "Se quito el inicio automatico de la version anterior" }
Get-CimInstance Win32_Process -Filter "name='pythonw.exe' or name='python.exe'" |
  Where-Object { $_.CommandLine -like "*servidor.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
$ws = New-Object -ComObject WScript.Shell
$icono = Join-Path $raiz "app\web\img\icono.ico"
$destinos = @(
  @{ruta = Join-Path ([Environment]::GetFolderPath("Desktop")) "Bloom.lnk"; args = "`"$raiz\abrir_bloom.vbs`""},
  @{ruta = Join-Path ([Environment]::GetFolderPath("Startup")) "Bloom.lnk"; args = "`"$raiz\abrir_bloom.vbs`" /inicio"}
)
foreach ($d in $destinos) {
  $l = $ws.CreateShortcut($d.ruta)
  $l.TargetPath = "$env:WINDIR\System32\wscript.exe"
  $l.Arguments = $d.args
  $l.WorkingDirectory = $raiz
  $l.IconLocation = $icono
  $l.Description = "Bloom, coach personal con aprendizaje por refuerzo"
  $l.Save()
  Write-Host "Acceso creado:" $d.ruta
}
