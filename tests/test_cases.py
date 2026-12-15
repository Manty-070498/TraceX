import pytest
from fastapi import HTTPException
from backend.cases import validate,Change

def draft(**kw):
    return Change(**(dict(version=1,state="Investigating",owner="SOC",severity="High",priority="Medium")|kw))

@pytest.mark.parametrize("state,update",[
    ("Open",dict(state="Closed",note="done")),
    ("Investigating",dict(state="Resolved")),
    ("Closed",dict(state="Open")),
    ("Closed",dict(state="Investigating",note="new")),
    ("Open",dict(version=0)),
    ("Investigating",dict()),
])
def test_invalid(state,update):
    with pytest.raises(HTTPException):
        validate(draft(state=state).model_dump(),draft(**update))

def test_lifecycle():
    old=None
    for n,state in enumerate(["Open","Investigating","Resolved","Closed","Open"]):
        new=draft(version=n,state=state,note="documented")
        validate(old,new)
        old=new.model_dump()|{"version":n+1}

