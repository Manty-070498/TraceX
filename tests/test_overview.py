from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from tests.test_ingest import client,send
from backend.check_phase07 import SAMPLE

def test_overview(client):
    assert client.get('/api/overview').json()['events']==0
    for path in Path('samples').glob('*'):
        send(client,path.name,path.read_bytes())
    send(client,'Wazuh.jsonl',SAMPLE.read_bytes())
    for hours in [1,6,24,168]:
        data=client.get(f'/api/overview?hours={hours}').json()
        assert sum(data['trend']['counts'])==data['events']==9
        assert data['critical']==1 and data['opened']==2
        assert data['distribution']=={'Medium':2,'Low':1}
        assert len(data['latest'])==9 and 'payload' not in data['latest'][0]
    assert client.get('/api/overview?hours=0').status_code==422

def test_sign_in_out(monkeypatch,client):
    base='http://127.0.0.1:8001'
    monkeypatch.setattr('backend.access.password',lambda:'sample')
    with TestClient(app,base_url=base) as c:
        assert c.get('/',headers={'accept':'text/html'}).url.path=='/login'
        assert c.get('/api/session').status_code==401
        assert c.post('/login',headers={'origin':'http://other.invalid'}).status_code==403
        form={'username':'analyst','password':'wrong'}
        assert c.post('/login',data=form,headers={'origin':base}).status_code==401
        form['password']='sample'
        response=c.post('/login',data=form,headers={'origin':base},follow_redirects=False)
        assert response.status_code==303 and 'HttpOnly' in response.headers['set-cookie']
        assert c.get('/api/session').status_code==200
        cookie=c.cookies.get('tracex_session')
        c.post('/logout',headers={'origin':base})
        assert c.get('/api/session',headers={'cookie':'tracex_session='+cookie}).status_code==401

