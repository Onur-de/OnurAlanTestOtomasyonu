Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
motorDir = fso.GetParentFolderName(WScript.ScriptFullName)
rootDir = fso.GetParentFolderName(motorDir)
batPath = motorDir & "\saatlik_gorev.bat"
shell.CurrentDirectory = rootDir
rc = shell.Run("cmd.exe /c """ & batPath & """", 0, True)
WScript.Quit rc
