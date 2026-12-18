const el = id => document.getElementById(id);
let imageMode = false, previewURL, pending;
for(let n=1;n<=12;n++) el('k').add(new Option('Top '+n,n,false,n===3));

function clearResults(){
  pending?.abort();
  pending = null;
  el('go').disabled = false;
  el('results').hidden = true;
  el('status').textContent = '';
}
function switchMode(value){
  if(value===imageMode) return;
  clearResults();
  imageMode=value;
  el('textMode').setAttribute('aria-pressed',!value);
  el('imageMode').setAttribute('aria-pressed',value);
  el('query').hidden=value;
  el('pick').hidden=!value;
  el('preview').hidden=!value||!previewURL;
}
el('down').onclick=event=>{
  if(el('results').hidden){
    event.preventDefault();
    el('search').requestSubmit();
  }
};
el('textMode').onclick=()=>switchMode(false);
el('imageMode').onclick=()=>switchMode(true);
el('query').oninput=el('k').onchange=clearResults;
el('file').onchange=()=>{
  clearResults();
  if(previewURL) URL.revokeObjectURL(previewURL);
  const file=el('file').files[0];
  previewURL=file?URL.createObjectURL(file):null;
  el('filename').textContent=file?.name||'＋ 选择图片';
  el('preview').hidden=!file;
  if(file) el('preview').src=previewURL;
};
el('preview').onerror=()=>{el('preview').hidden=true};
const dialog=document.querySelector('dialog');
el('close').onclick=()=>dialog.close();
function span(parent,cls,text){
  const item=document.createElement('span');
  item.className=cls;
  item.textContent=text;
  parent.append(item);
}
function resultCard(row){
  const btn=document.createElement('button');
  btn.className='card';
  const frame=document.createElement('span'), photo=new Image();
  frame.className='frame';
  photo.alt=row.caption||row.headline;
  photo.src=row.image_url;
  frame.append(photo);
  const meta=document.createElement('span');
  meta.className='meta';
  span(meta,'id',row.display_id);
  span(meta,'name',row.headline||row.caption);
  const score=document.createElement('em');
  score.textContent=row.score.toFixed(3);
  meta.append(score);
  btn.append(frame,meta);
  if(imageMode) span(btn,'caption',row.text||row.caption);
  btn.onclick=()=>{
    el('large').src=row.image_url;
    el('large').alt=photo.alt;
    dialog.querySelector('h3').textContent=row.headline;
    el('desc').textContent=row.caption||row.text;
    dialog.showModal();
  };
  return btn;
}
el('search').onsubmit=async event=>{
  event.preventDefault();
  clearResults();
  const q=el('query').value.trim(), file=el('file').files[0], k=Number(el('k').value);
  if(imageMode?!file:!q){
    el('status').textContent=imageMode?'请先选择图片':'请输入搜索内容';
    return;
  }
  if(imageMode&&file.size>10*1024*1024){
    el('status').textContent='请选择 10 MiB 以内的图片';
    return;
  }
  const req=new AbortController();
  pending=req;
  const opts={method:'POST',signal:req.signal};
  if(imageMode){
    opts.body=new FormData();
    opts.body.append('file',file);
    opts.body.append('top_k',String(k));
  }else{
    opts.headers={'Content-Type':'application/json'};
    opts.body=JSON.stringify({text:q,top_k:k});
  }
  el('go').disabled=true;
  el('status').textContent='Searching…';
  try{
    const url=imageMode?'/search/image':'/search/text';
    const res=await fetch(url+'?include_chart=true&compact='+(innerWidth<=620),opts);
    if(!res.ok) throw Error(res.status>=500?'服务暂时不可用，请稍后再试。':imageMode?'请检查图片格式、大小和内容。':'请检查文字和返回数量。');
    const data=await res.json();
    if(pending!==req)return;
    const rows=data.results, best=rows[0];
    if(!best)throw Error('暂无结果');
    el('grid').classList.toggle('reading',imageMode);
    const heading=imageMode?'Image matches':q;
    el('title').textContent=heading;
    el('title').classList.toggle('long',heading.length>32);
    el('count').textContent='Top '+rows.length+(rows.length<k?' · 全库 '+data.total+' 条':'');
    el('best').textContent='最佳匹配 '+best.display_id+' · '+best.score.toFixed(3);
    el('grid').replaceChildren(...rows.map(resultCard));
    const plot=el('plot');
    plot.hidden=!data.chart_png;
    el('chartError').hidden=!!data.chart_png;
    plot.onerror=()=>{plot.hidden=true;el('chartError').hidden=false};
    if(data.chart_png) plot.src='data:image/png;base64,'+data.chart_png;
    plot.alt=data.all_scores.map(x=>x.display_id+' '+x.score.toFixed(3)).join('，');
    el('status').textContent='';
    el('results').hidden=el('down').hidden=false;
    el('results').scrollIntoView({block:'start'});
  }catch(err){
    if(pending===req)el('status').textContent=err instanceof TypeError?'连接失败，请检查服务。':err.message;
  }finally{
    if(pending===req){pending=null;el('go').disabled=false}
  }
};
