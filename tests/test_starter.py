import asyncio, base64, sys
sys.path.insert(0, ".")
import verify, taskbridge
class D:
  def __init__(s, p): s.path=p; s.kind="file"; s.templates={}
class CL: deliverables=[D("/app/out/model.ifc")]
class Sess:
  def __init__(s): s.files={"/app/out/model.ifc": b"ISO-10303-21;\nHEADER;ENDSEC;DATA;ENDSEC;END-ISO-10303-21;\n"}
  async def read_result(s, p):
    if p not in s.files: return {"ok": False}
    d=s.files[p]; return {"ok": True, "size": len(d), "content_b64": base64.b64encode(d).decode()}
async def main():
  s=Sess(); cl=CL()
  print("snap", await verify.snapshot_starters(s, cl))
  r=await verify.verify(s, cl); print("same:", [i[:40] for i in r.issues])
  s.files["/app/out/model.ifc"]=b"ISO-10303-21;\nHEADER;ENDSEC;DATA;#1=IFCBUILDING('x');ENDSEC;END-ISO-10303-21;\n"
  r=await verify.verify(s, cl); print("changed:", [i[:40] for i in r.issues], "ok", len(r.ok))
asyncio.run(main())
