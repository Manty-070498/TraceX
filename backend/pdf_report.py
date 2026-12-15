"""Generate an incident snapshot in memory without modifying evidence."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, KeepTogether)
from sqlalchemy import select
from sqlalchemy.orm import Session
from .schema_v1 import Evidence
from .correlation import report
from .attack import annotate, RULESET, TECHNIQUES
from .brief import brief
from .evidence import digest

fonts = Path(reportlab.__file__).parent / "fonts"
for key,file in (("TX","Vera.ttf"),("TXB","VeraBd.ttf")):
    pdfmetrics.registerFont(TTFont(key,str(fonts/file)))

NAVY="#10283E"
TEAL="#006D69"
INK="#233B4D"
MUTED="#496073"
PALE="#EFF5F7"
RED="#A72F41"
W,H=A4
WIDTH=W-96

def snapshot(engine,number):
    with Session(engine) as db:
        if engine.dialect.name=="postgresql":
            db.connection(execution_options={"isolation_level":"REPEATABLE READ"})
        cases=annotate(db,report(db,0,number))["items"]
        if not cases:
            return None
        case=cases[0]
        case["brief"]=brief(case)
        case["files"]=[]
        ids={e["evidence"] for e in case["events"]}
        for row in db.scalars(select(Evidence).where(Evidence.id.in_(ids)).order_by(Evidence.id)
                              .execution_options(yield_per=1)):
            ts=row.acquired_at
            if ts.tzinfo:
                ts=ts.astimezone(timezone.utc)
            case["files"].append(dict(id=row.id,name=row.filename,collector=row.collector,
                acquired=ts.strftime("%Y-%m-%d %H:%M:%S"),stored=row.sha256,observed=digest(row.payload)))
        return case

def para(value,size=10,color=INK,bold=False,after=0):
    clean="".join(c if c.isprintable() else " " for c in str(value))
    return Paragraph(escape(clean),ParagraphStyle("tx",fontName="TXB" if bold else "TX",
        fontSize=size,leading=size*1.4,textColor=colors.HexColor(color),spaceAfter=after,
        splitLongWords=True))

def grid(rows,widths):
    table=Table(rows,colWidths=widths,repeatRows=1,splitInRow=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(NAVY)),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor(PALE),colors.white]),
        ("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),8),
        ("BOTTOMPADDING",(0,0),(-1,-1),8),("LINEBELOW",(0,-1),(-1,-1),.6,colors.HexColor("#BBCCD2"))]))
    return table

def mapping(event):
    a=event["attack"]
    latest=next(iter(a["history"]),None)
    choice=latest["technique"] if latest and latest["ruleset"]==RULESET else "auto"
    key=a["suggestion"] if choice=="auto" else choice
    entry=TECHNIQUES.get(key)
    label=key+" / "+entry["name"] if entry else "Unmapped"
    if choice!="auto":
        return label,"Analyst decision",latest["analyst"]+" - "+latest["note"]
    return label,(a["confidence"]+" confidence" if key else "Insufficient evidence"),a["why"]

def render(case):
    stream=BytesIO()
    number=case["id"]
    created=datetime.now(timezone.utc).strftime("%d %b %Y  %H:%M UTC")
    doc=SimpleDocTemplate(stream,pagesize=A4,leftMargin=42,rightMargin=42,
        topMargin=65,bottomMargin=54,title=f"TraceX Incident {number}",author="TraceX")
    def frame(c,doc):
        c.saveState()
        c.setFillColor(colors.HexColor(NAVY))
        c.rect(0,H-48,W,48,fill=1,stroke=0)
        c.setFillColor(colors.white)
        c.setFont("TXB",14)
        c.drawString(48,H-30,"TraceX")
        c.setFont("TX",8)
        c.drawRightString(W-48,H-29,f"INCIDENT  #{number}     /     INVESTIGATION REPORT")
        c.setStrokeColor(colors.HexColor("#C9D9DF"))
        c.line(48,42,W-48,42)
        c.setFillColor(colors.HexColor(MUTED))
        c.drawString(48,26,"INTERNAL     /     Generated "+created)
        c.drawRightString(W-48,26,f"Page {doc.page}")
        c.restoreState()
    events=case["events"]
    info=case["brief"]
    parts=[]
    def heading(section,title):
        parts.extend([para(section,9,TEAL,True,5),para(title,23,NAVY,True,12)])
    def head(*labels):
        return [para(x,8,"#FFFFFF",True) for x in labels]
    heading("01    /    INCIDENT OVERVIEW",case["title"])
    stats=[f"{case['risk']}/100",case["severity"],case["status"].capitalize(),
           str(len(events)),f"{info['minutes']:g} min"]
    parts.extend([grid([head("Risk score","Priority","Status","Events","Duration"),
        [para(x,12,RED if i<2 and case["risk"]>=80 else NAVY,True) for i,x in enumerate(stats)]],[WIDTH/5]*5),
        Spacer(1,16),para(info["summary"],11,INK,False,8),para(info["caveat"],10,TEAL,True,18),
        para("Timeline and risk contributions",14,NAVY,True,5),
        para(f"TraceX linked these events by host and account within a {case['minutes']}-minute window. Each signal category scores once. The score indicates review priority.",9,MUTED,False,10)])
    rows=[head("Event / UTC","Activity / source","Risk contribution","Evidence")]
    for e in events:
        time=datetime.fromisoformat(e["time"])
        source=e["source"]
        if e.get("wazuh"):
            source+=" / Rule "+e["wazuh"]["rule_id"]+" / Level "+str(e["wazuh"]["level"])
        rows.append([[para(f"#{e['id']}   "+time.strftime("%H:%M:%S"),8.5,NAVY,True),para(time.date(),8,MUTED)],
                     [para(e["activity"],9,INK,True),para(source+" / "+(e["ip"] or "No IP"),8,MUTED)],
                     para(e["reason"],8.5),para(f"#{e['evidence']} / row {e['row']}",8.5)])
    parts.extend([grid(rows,[93,178,143,WIDTH-414]),PageBreak()])
    heading("02    /    ANALYST REVIEW","Technique assessment")
    parts.append(para(f"MITRE ATT&CK suggestions use TraceX rules v{RULESET}. Confidence describes the mapping. A suggested technique does not confirm malicious intent.",9,MUTED,False,10))
    rows=[head("Event","Technique","Assessment and basis")]
    for e in events:
        label,state,why=mapping(e)
        rows.append([para("#"+str(e["id"]),9,NAVY,True),para(label,9,TEAL,True),
                     [para(state,8.5,NAVY,True),para(why,8.5)]])
    parts.extend([grid(rows,[52,157,WIDTH-209]),Spacer(1,18),para("Evidence integrity",14,NAVY,True,4),
        para("TraceX recalculated SHA-256 from the stored bytes at export. A match confirms consistency with the recorded hash. Collector names are self-reported.",9,MUTED,False,10)])
    for f in case["files"]:
        ok=f["stored"]==f["observed"]
        block=[para(f"#{f['id']}   {f['name']}    /    "+("HASH MATCH" if ok else "HASH MISMATCH"),10,TEAL if ok else RED,True,2),
               para(f"Collected by {f['collector']}   /   {f['acquired']} UTC",8.5,MUTED,False,2),
               para("Stored   "+f["stored"],8)]
        if not ok:
            block.append(para("Observed   "+f["observed"],8,RED))
        parts.append(KeepTogether(block+[Spacer(1,12)]))
    parts.append(PageBreak())
    heading("03    /    RESPONSE PLAN","Investigation and remediation")
    parts.append(para("Verify each finding against its source records. The following actions require analyst review. TraceX has not applied these changes.",10,MUTED,False,16))
    for i,f in enumerate(info["findings"],1):
        parts.append(KeepTogether([para(f"{i:02d}    {f['label']}",12,NAVY,True,3),
            para("EVENTS    "+", ".join("#"+str(k) for k in f["ids"]),8,TEAL,True,5),
            para("Verify   /   "+f["check"],9.5,INK,False,4),
            para("Respond   /   "+f["remedy"],9.5,INK,False,16)]))
    doc.build(parts,onFirstPage=frame,onLaterPages=frame)
    return stream.getvalue()
