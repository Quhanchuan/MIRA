"""先传 before，手动重启服务后传 after。"""
import json,sys,hashlib
from pathlib import Path
import httpx
root=Path(__file__).resolve().parents[1]
out=root/'evidence/stage5'
db=root/'database'
def main():
    stage=sys.argv[1]
    assert stage in ('before','after')
    result={}
    result['files']={p.relative_to(db).as_posix():[p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).hexdigest()] for p in db.rglob('*') if p.is_file()}
    with httpx.Client(base_url='http://127.0.0.1:8000',trust_env=False,timeout=60) as c:
        result['health']=c.get('/health').json()
        assert result['health']==dict(ready=True,total=100,dimension=512)
        for mode in ['text','image']:
            for k in [1,3,5,12]:
                args=dict(json={'text':'a panda','top_k':k}) if mode=='text' else dict(files={'file':('08.jpg',(db/'images/08.jpg').read_bytes())},data={'top_k':k})
                data=c.post('/search/'+mode,**args).raise_for_status().json()
                assert len(data['all_scores'])==100 and len(data['results'])==k
                assert set(data)=={'mode','results','top_k','total','all_scores'}
                result[mode+str(k)]=data
        for k in [0,-1,1.5,'abc']:
            assert c.post('/search/text',json={'text':'a','top_k':k}).status_code==422
            assert c.post('/search/image',files={'file':b'x'},data={'top_k':k}).status_code==422
        assert c.post('/search/text',json={'text':'  '}).status_code==422
        assert c.post('/search/image',files={'file':b'bad'}).status_code==400
        assert c.get('/images/unknown').status_code==404
    assert not list((root/'uploads').iterdir())
    (out/(stage+'.json')).write_text(json.dumps(result,indent=2))
    if stage=='after':
        assert result==json.loads((out/'before.json').read_text())
    print(stage,'PASS',len(result['files']),'files and 8 retrievals, 11 error responses')
if __name__=='__main__':main()
