// SPDX-License-Identifier: GPL-3.0-only
// Optional bilingual captions. Only fetch the source of this translated track from YouTube.
(function () {
  'use strict';
  const url=$request.url, text=$response.body, limit=1572864;
  let done=false;
  function finish(body) {
    if(!done) { done=true; $done(body ? {body} : {}); }
  }
  function combine(original) {
    const index=new Map();
    const record=(t,line)=>{
      if (Number.isFinite(t) && line && line.length<8192 && !index.has(t)) index.set(t,line);
    };
    if (/^\s*\{/.test(text)) {
      const source=JSON.parse(original), translation=JSON.parse(text);
      for(const row of source.events) {
        if(Array.isArray(row.segs)) record(row.tStartMs,row.segs.map(s=>s.utf8||'').join('').trim());
      }
      let edits=0;
      for(const row of translation.events) {
        const a=index.get(row.tStartMs);
        if(!a || !row.segs?.length) continue;
        const b=row.segs.map(s=>s.utf8||'').join('').trim();
        if(!b || a===b || b.includes(a)) continue;
        row.segs.push({utf8:'\n'+a});
        if(++edits > 12000) return;
      }
      if(edits) return JSON.stringify(translation);
    } else if (/^\s*</.test(text)) {
      // XML srv3 and legacy timedtext. Never insert tags from the second response.
      const cues=/<(p|text)\b([^>]*?)>([\s\S]*?)<\/\1>/g;
      const time=attrs=>{
        const m=attrs.match(/\b(t|start)="(\d+(?:\.\d+)?)"/);
        return m ? Math.round(Number(m[2])*(m[1]==='t'?1:1000)) : NaN;
      };
      const plain=s=>s.replace(/<[^>]*>/g,'').trim();
      original.replace(cues,(_,tag,attrs,line)=>{record(time(attrs),plain(line)); return '';});
      let budget=limit;
      const merged=text.replace(cues,(all,tag,attrs,line)=>{
        const a=index.get(time(attrs)), b=plain(line);
        if(!a || !b || a===b || b.includes(a) || a.includes('<') || (budget-=a.length)<0) return all;
        const extra=tag==='p' && /<s\b/.test(line) ? '<s>&#10;'+a+'</s>' : '&#10;'+a;
        return '<'+tag+attrs+'>'+line+extra+'</'+tag+'>';
      });
      if(merged!==text) return merged;
    }
  }
  try {
    if(!/^https:\/\/(?:www\.youtube\.com|youtubei\.googleapis\.com)\/api\/timedtext\?[^#\s\\]+$/.test(url) ||
       typeof text!=='string' || text.length>limit || !/^\s*[<{]/.test(text) ||
       !/[?&]tlang=zh(?:-Hans|-Hant)?(?:&|$)/i.test(url) ||
       /[?&]lang=zh(?:-[^&]*)?(?:&|$)/i.test(url)) return finish();
    const [base,query]=url.split(/\?(.+)/);
    const source=base+'?'+query.split('&').filter(x=>!/^tlang=/i.test(x)).join('&');
    if(source===url || /[?&]tlang=/i.test(source)) return finish();
    $httpClient.get({url:source,timeout:3,'auto-redirect':false},(error,res,body)=>{
      try {
        if(error || Number(res?.status ?? res?.statusCode)!==200 || typeof body!=='string' || body.length>limit) return finish();
        const result=combine(body);
        finish(result && result.length<=2*limit ? result : null);
      } catch (_) { finish(); }
    });
  } catch (_) { finish(); }
})();
