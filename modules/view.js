// SPDX-License-Identifier: GPL-3.0-only
// Bilibili ViewUnite, single uncompressed gRPC response. Retain all unknown bytes.
(function () {
  'use strict';
  function concat(parts) {
    const out = new Uint8Array(parts.reduce((n,p) => n+p.length,0));
    let pos=0;
    for (const part of parts) { out.set(part,pos); pos+=part.length; }
    return out;
  }
  function pack(n) {
    const bytes=[];
    while(n>=128) { bytes.push((n%128)+128); n=Math.floor(n/128); }
    return bytes.concat(n);
  }
  let budget=24000;
  function parse(buf) {
    const fields=[];
    let pos=0;
    function number() {
      let v=0;
      for(let i=0; i<10 && pos<buf.length; ++i) {
        const c=buf[pos++];
        v+=(c&127)*2**(i*7);
        if(c<128) return v;
      }
      throw Error();
    }
    while(pos<buf.length) {
      if (--budget<0) throw Error();
      const start=pos, tag=number(), id=Math.floor(tag/8), w=tag%8;
      if (!id || id>536870911) throw Error();
      let value, sub;
      if(w===2) {
        const n=number();
        sub=buf.subarray(pos,pos+n);
        pos+=n;
      } else if(w===0) value=number();
      else if(w===1 || w===5) pos+=w===1?8:4;
      else throw Error();
      if(pos>buf.length) throw Error();
      fields.push({id,value,sub,bytes:buf.subarray(start,pos)});
    }
    return fields;
  }
  const steps={
    View:{7:'drop',5:'tabs'}, tabs:{1:'tab'}, tab:{2:'intro'}, intro:{2:'module'},
    AIRelateAsync:{1:'drop',2:'list'}, list:{1:'module'}, module:{22:'RelatesFeed'},
    RelatesFeed:{1:'card'}, ViewProgress:{1:'guide'}, guide:{1:'drop'}
  };
  function process(buf,stage) {
    const fs=parse(buf);
    const type=fs.find(f=>f.id===1 && f.value!==undefined)?.value;
    if(stage==='card') {
      if([4,5,11].includes(type) || fs.some(f=>f.id===11 && f.sub?.length)) return null;
      return buf;
    }
    if(stage==='module') {
      if([18,29,55].includes(type)) return null;
      if(type!==28) return buf;
    }
    let changed=false;
    const out=[];
    for(const f of fs) {
      const next=steps[stage][f.id];
      if(!next || !f.sub) {out.push(f.bytes);continue;}
      const value=next==='drop'?null:process(f.sub,next);
      if(value===f.sub) out.push(f.bytes);
      else {
        changed=true;
        if(value!==null) out.push(pack(f.id*8+2),pack(value.length),value);
      }
    }
    return changed ? concat(out) : buf;
  }
  function filter() {
    const method=$request.url.split('?')[0].split('/').pop();
    if (!['View','RelatesFeed','AIRelateAsync','ViewProgress'].includes(method)) return;
    const headers=Object.assign({},$response.headers);
    for(const key of Object.keys(headers)) {
      if(/^grpc-status$/i.test(key) && Number(headers[key])!==0) return;
      if(/^content-type$/i.test(key) && !/^application\/grpc(?:\+proto)?(?:;|$)/i.test(headers[key])) return;
      if(/^content-length$/i.test(key)) delete headers[key];
    }
    const buf=new Uint8Array($response.body || $response.bodyBytes);
    if(buf.length<5 || buf.length>1048576 || buf[0]!==0 ||
       new DataView(buf.buffer).getUint32(1)!==buf.length-5) return;
    const raw=buf.subarray(5), result=process(raw,method);
    if(result===raw) return;
    const body=new Uint8Array(result.length+5);
    new DataView(body.buffer).setUint32(1,result.length);
    body.set(result,5);
    return {body,headers};
  }
  let out;
  try {out=filter();} catch (_) {}
  $done(out || {});
})();
