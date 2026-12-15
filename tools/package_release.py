"""Build a source-only archive from reviewed paths."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import re
import tempfile
import subprocess
import argparse

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"tools/release-files.txt"
BAD=re.compile(rb"gsk_[\w-]{20,}|gh[pousr]_\w{25,}|github_pat_\w{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[A-Z0-9]{16}|[A-Za-z]:\\Users\\[^\\\r\n]+\\",re.I)

def validate_name(name):
    parts=name.casefold().split("/")
    if (not re.fullmatch(r"[A-Za-z0-9_./-]+",name) or
        any(p in ("",".","..",".git",".venv","dist","node_modules","secrets","backups",
                  "evidence","reports","release",".vscode","__pycache__") or
            p.startswith((".env",".tracex-")) or p.endswith(".") for p in parts) or
        parts[-1].endswith((".pem",".key",".pfx",".p12",".log",".sql",".dump",".sqlite",
                            ".sqlite3",".db",".zip",".pdf",".pcap",".pcapng",".bak"))):
        raise ValueError("Excluded release path")

def build(check_tracked=False):
    secrets=[]
    for name in (".env",".tracex-key",".tracex-groq"):
        file=ROOT/name
        if file.is_file():
            for line in file.read_bytes().splitlines():
                value=(line.partition(b"=")[2] if name==".env" else line).strip().strip(b"'\"")
                if len(value)>=12:
                    secrets.append(value)
    names=MANIFEST.read_text(encoding="utf-8-sig").splitlines()
    for name in names:
        validate_name(name)
    if check_tracked:
        tracked=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode("utf8").split("\0")[:-1]
        if set(tracked)!=set(names):
            raise ValueError("Git index differs from the approved release manifest. Review git status and tools/release-files.txt.")
    if len(names)!=len(set(name.casefold() for name in names)):
        raise ValueError("Duplicate manifest entry")
    out=ROOT/"release"
    out.mkdir(exist_ok=True)
    final=out/"TraceX-Phase19.zip"
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        path=Path(tmp)/final.name
        with ZipFile(path,"w",ZIP_DEFLATED) as archive:
            for name in names:
                file=ROOT/name
                if (not name or file.resolve()!=file or not file.is_relative_to(ROOT)
                    or ".." in file.parts or file.name.startswith((".env",".tracex-"))
                    or any(x in file.parts for x in ("backups",".git","node_modules","evidence",".venv","dist"))
                    or file.suffix.lower() in (".pem",".key",".pcap",".zip",".db",".log",".pdf")):
                    raise ValueError("Excluded path "+name)
                data=file.read_bytes()
                if BAD.search(data) or any(key in data for key in secrets):
                    raise ValueError("Review possible sensitive content in "+name)
                archive.writestr("TraceX/"+name,data)
        with ZipFile(path) as archive:
            if archive.testzip() or len(archive.namelist())!=len(names):
                raise ValueError("Invalid release archive")
        path.replace(final)
    digest=hashlib.sha256(final.read_bytes()).hexdigest()
    final.with_suffix(".sha256").write_text(digest+"  "+final.name+"\n",encoding="ascii")
    print(len(names),"files checked.",digest)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check-tracked",action="store_true")
    build(parser.parse_args().check_tracked)

