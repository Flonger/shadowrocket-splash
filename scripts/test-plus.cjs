'use strict';
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
let count=0;
function run(name,url,body,arg='',origin=null,headers={}) {
  let calls=0, result, requests=[];
  const ctx={
    $request:{url,headers:{}},$response:{body,headers,status:200},$argument:arg,
    $done(v){calls++;result=v;},
    $httpClient:{get(req,cb){requests.push(req);cb(!origin,{status:origin?200:503},origin);}}
  };
  vm.runInNewContext(fs.readFileSync('modules/'+name+'.js','utf8'),ctx,{timeout:1000});
  assert.equal(calls,1);
  if(name!=='subtitles')assert.equal(requests.length,0);
  count++;
  return {result:result.body,requests};
}
function feed(arg,obj,url='https://api.weibo.cn/2/searchall?x=1') {
  const v=run('feed',url,JSON.stringify(obj),arg).result;
  return v ? JSON.parse(v) : obj;
}
const note={model_type:'note',id:1}, ad={ads_info:{id:1}}, live={model_type:'live_v2'}, shop={note_attributes:['goods']};
const x={data:[ad,note,live,shop]};
assert.deepEqual(feed('xhs|false|false',x),{data:[note,live,shop]});
assert.deepEqual(feed('xhs|true|false',x),{data:[note,shop]});
assert.deepEqual(feed('xhs|false|true',x),{data:[note,live]});
assert.deepEqual(feed('xhs',{data:{items:[ad,note]}}),{data:{items:[note]}});
const wb={data:{itemid:'c_type:51'}};
assert.deepEqual(feed('weibo|||true',{items:[wb,{data:{mblogtypename:'广告'}},note]}),{items:[note]});
assert.deepEqual(feed('weibo|||false',{items:[wb,{data:{promotion:{id:5}}},note]}),{items:[wb,note]});
assert.equal(run('feed','', '{"statuses":[{"id":9223372036854775806},{"mblogtypename":"广告"}]}','weibo').result,'{"statuses":[{"id":9223372036854775806}]}');
assert.deepEqual(feed('zhihu',{data:[{type:'feed_advert'},{type:'reading'},note],paging:{next:3}}),{data:[{type:'reading'},note],paging:{next:3}});
assert.deepEqual(feed('wx',{base_resp:{ret:0},advertisement_info:[{}],advertisement_num:1}),{base_resp:{ret:0},advertisement_num:0,advertisement_info:[]});
assert.deepEqual(feed('fq',{data:{cell_list:[note,{is_ad:1},{type:'ad_card'},{ad_info:null}]}}),{data:{cell_list:[note,{ad_info:null}]}});
const banner={card_goto:'banner',banner_item:[note]};
assert.deepEqual(feed('bili',{data:{items:[{card_type:'cm_v1',card_goto:'ad_web'},note,{...banner,banner_item:[note,{type:'ad'}]}]}}),{data:{items:[note,banner]}});
for(const kind of ['bili','weibo','zhihu','xhs','wx','fq']) {
  for(const raw of ['not JSON','null','[]','{"data":{"items":["ok",null,{}]}}','{"code":-1,"data":[{"is_ad":true}],"ad_info":1}','{"data":[{"model_type":"note"}]}']) {
    assert.equal(run('feed','',raw,kind).result,undefined);
  }
}
function frame(a){return [0,0,0,0,a.length,...a];}
const video=(path,bytes,h)=>run('view','https://app.bilibili.com/bilibili.app.viewunite.v1.View/'+path,bytes,'',null,h).result;
const normal=[10,2,8,1], ads=[10,2,8,4];
assert.deepEqual([...video('RelatesFeed',frame([...normal,...ads]))],frame(normal));
assert.deepEqual([...video('View',frame([58,2,8,1,8,5]))],frame([8,5]));
assert.deepEqual([...video('ViewProgress',frame([10,4,10,0,18,0]))],frame([10,2,18,0]));
assert.deepEqual([...video('AIRelateAsync',frame([10,0,18,0]))],frame([18,0]));
for(const v of [[],frame([255]),frame([10,22,2]),frame(normal),[1,...frame(ads).slice(1)],[...frame(ads),...frame(normal)]])assert.equal(video('RelatesFeed',v),undefined);
assert.equal(video('RelatesFeed',frame(ads),{'grpc-status':'7'}),undefined);
const url='https://www.youtube.com/api/timedtext?v=vid&lang=en&sig=xx&tlang=zh-Hans&fmt=json3';
const json=s=>JSON.stringify({events:[{tStartMs:100,segs:[{utf8:s}]}]});
const dual=(body,src,u=url)=>run('subtitles',u,body,'',src);
const pair=dual(json('你好'),json('Hello'));
assert.equal(pair.requests.length,1);
assert.equal(pair.requests[0].url,url.replace('&tlang=zh-Hans',''));
assert.equal(pair.requests[0].headers,undefined);
assert.equal(JSON.parse(pair.result).events[0].segs[1].utf8,'\nHello');
assert.equal(dual('<p t="0">你好</p>','<p t="0">Hello</p>').result,'<p t="0">你好&#10;Hello</p>');
for(const u of [url.replace('www.youtube.com','evil.invalid'),url.replace('lang=en','lang=zh'),url.replace('&tlang=zh-Hans','')])assert.equal(dual(json('hi'),json('source'),u).requests.length,0);
for(const source of [null,'error',json('你好'),json('hi').replace('100','220')])assert.equal(dual(json('你好'),source).result,undefined);
console.log('Plus script cases',count);
