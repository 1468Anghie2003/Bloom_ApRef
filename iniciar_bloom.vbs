' Arranca el servidor local de Bloom sin ventana. Si ya esta corriendo, no hace nada.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
raiz = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = raiz
py = raiz & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(py) Then py = "pythonw.exe"
sh.Run """" & py & """ """ & raiz & "\app\servidor.py""", 0, False
