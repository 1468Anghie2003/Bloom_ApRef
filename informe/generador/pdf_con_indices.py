"""Abre el Word en LibreOffice, actualiza los tres índices y exporta un PDF de revisión.
Uso: python pdf_con_indices.py entrada.docx salida.pdf"""
import os, subprocess, sys, time
import uno
from com.sun.star.beans import PropertyValue

ent, sal = (os.path.abspath(x) for x in sys.argv[1:3])
proc = subprocess.Popen(["soffice", "--headless", "--norestore", "--accept=socket,host=localhost,port=2002;urp;"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctx = None
for _ in range(60):
    try:
        local = uno.getComponentContext()
        res = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        ctx = res.resolve("uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext")
        break
    except Exception:
        time.sleep(1)
smgr = ctx.ServiceManager
desk = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
def pv(n, v):
    p = PropertyValue(); p.Name, p.Value = n, v; return p
doc = desk.loadComponentFromURL(uno.systemPathToFileUrl(ent), "_blank", 0, (pv("Hidden", True),))
idx = doc.getDocumentIndexes()
print("indices", idx.getCount())
for _ in range(2):
    for i in range(idx.getCount()):
        idx.getByIndex(i).update()
doc.refresh()
doc.storeToURL(uno.systemPathToFileUrl(sal), (pv("FilterName", "writer_pdf_Export"),))
doc.close(True)
proc.terminate()
print("ok", sal)
