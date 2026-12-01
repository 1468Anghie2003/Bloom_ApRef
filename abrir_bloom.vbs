' Abre Bloom como aplicacion. Primero se asegura de que el servidor este encendido.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
raiz = fso.GetParentFolderName(WScript.ScriptFullName)
url = "http://127.0.0.1:5173/"

Function Vivo()
  On Error Resume Next
  Dim h : Set h = CreateObject("MSXML2.ServerXMLHTTP.6.0")
  h.setTimeouts 800, 800, 800, 800
  h.Open "GET", url & "api/inicio", False
  h.Send
  Vivo = (Err.Number = 0 And h.Status = 200)
End Function

If Not Vivo() Then
  sh.Run "wscript.exe """ & raiz & "\iniciar_bloom.vbs""", 0, False
  For i = 1 To 40
    WScript.Sleep 500
    If Vivo() Then Exit For
  Next
End If

' Al encender la laptop se espera un poco para no competir con el arranque de Windows
If WScript.Arguments.Count > 0 Then WScript.Sleep 4000

On Error Resume Next
sh.Run "msedge --app=" & url & " --window-size=1440,900", 1, False
If Err.Number <> 0 Then
  Err.Clear
  sh.Run "chrome --app=" & url, 1, False
  If Err.Number <> 0 Then sh.Run url, 1, False
End If
