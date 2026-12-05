' ArgusWatch Nightly Review launcher: Task Scheduler starts this at 02:00 ("run only when logged on").
' Runs nightly_review.cmd with no console window (style 0), waits for it, and passes its exit code on.
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
WScript.Quit CreateObject("WScript.Shell").Run("""" & here & "\nightly_review.cmd""", 0, True)
