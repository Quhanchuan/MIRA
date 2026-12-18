"""独立从课程行和正式库 JPEG 复算，不调用建库函数。"""
from pathlib import Path
import json,hashlib,sys,html,csv,time
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from clip import CLIP
db=root/'database'
e=root/'evidence/stage4'
out=root/'evidence/stage5'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def clean(s):return ' '.join(html.unescape(s).split())
start=time.perf_counter()
def main():
    rows=read(db/'metadata.json')
    src=read(e/'sources.json')
    assert len(rows)==len(src)==len(set(x['article_id'] for x in rows))==100
    assert len(set(x['stored_sha256'] for x in src))==100
    assert {p.relative_to(db).as_posix():digest(p) for p in db.rglob('*') if p.is_file()}==read(e/'validated_hash.json')
    assert rows[:10]==read(e/'demo10/metadata.json')
    x,y=[np.load(db/(kind+'_features.npy'),allow_pickle=False) for kind in ('image','text')]
    for a,kind in [(x,'image'),(y,'text')]:
        assert a.shape==(100,512) and np.isfinite(a).all()
        np.testing.assert_allclose(np.linalg.norm(a,axis=1),1,atol=1e-5)
        np.testing.assert_array_equal(a[:10],np.load(e/'demo10'/(kind+'_features.npy')))
    model=CLIP()
    errors=[]
    for i,(s,r) in enumerate(zip(src,rows,strict=True)):
        assert r['display_id']==f'{i+1:02d}'
        assert all(s[k]==r[k] for k in ['article_id','url'])
        text=clean(s['caption']+' '+s['headline'])
        assert text==r['text']
        path=db/r['image']
        assert digest(path)==s['stored_sha256']
        with Image.open(path) as im:im.verify()
        v=model.encode_image(path)[0]
        t=model.encode_text(text)[0]
        np.testing.assert_allclose(x[i],v,atol=1e-6)
        np.testing.assert_allclose(y[i],t,atol=1e-6)
        errors.append([float(abs(v-x[i]).max()),float(abs(t-y[i]).max())])
        if (i+1)%10==0: print('re-encoded',i+1)
    result={'max_errors':np.max(errors,axis=0).tolist()}
    # 对每条完整原文和每张库内图做成对回查，独立用矩阵点积和稳定排序。
    matrix=x@y.T
    ranks=[]
    for label,a in [('image_to_text',matrix),('text_to_image',matrix.T)]:
        order=np.argsort(-a,axis=1,kind='stable')
        r=(order==np.arange(100)[:,None]).argmax(axis=1)+1
        result[label]={str(k):int((r<=k).sum()) for k in (1,3,5,12)}
        ranks.append(r)
    with (out/'paired.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['display_id','cosine','image_to_text_rank','text_to_image_rank'])
        for i,row in enumerate(rows):w.writerow([row['display_id'],float(matrix[i,i]),ranks[0][i],ranks[1][i]])
    result['seconds']=time.perf_counter()-start
    print(result)
    (out/'metrics.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
