#!/usr/bin/env python3
"""Ultra-lean copy: keep content + styles + numbering for bullets; drop settings/webSettings/app/core."""
import zipfile

SRC = '/filesystem/ALN-108_PreApplication_Response.docx'
DST = '/filesystem/ALN-108_PreApplication_Response_ultra.docx'
z = zipfile.ZipFile(SRC)

content_types = b'<?xml version=\'1.0\' encoding=\'UTF-8\' standalone=\'yes\'?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.numbering+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.styles+xml"/></Types>'

root_rels = b'<?xml version=\'1.0\' encoding=\'UTF-8\' standalone=\'yes\'?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'

doc_rels = b'<?xml version=\'1.0\' encoding=\'UTF-8\' standalone=\'yes\'?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>'

out = zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED)
out.writestr('[Content_Types].xml', content_types)
out.writestr('_rels/.rels', root_rels)
out.writestr('word/document.xml', z.read('word/document.xml'))
out.writestr('word/_rels/document.xml.rels', doc_rels)
out.writestr('word/styles.xml', z.read('word/styles.xml'))
out.writestr('word/numbering.xml', z.read('word/numbering.xml'))
out.close()
z.close()

import os, base64, hashlib
data = open(DST,'rb').read()
print("ultra size:", len(data), "bytes")
print("ultra md5:", hashlib.md5(data).hexdigest())
b = base64.b64encode(data).decode()
print("ultra b64 len:", len(b), "div4:", len(b)%4==0)
open('/tmp/ultra_b64.txt','w').write(b)
print("head:", b[:30], "tail:", b[-30:])
