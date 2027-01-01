// Run on synthetic data in a disposable, networkless container with no credentials.
const vm = require('node:vm');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const script = new vm.Script(fs.readFileSync(0, 'utf8'));
function run(path, bytes, args={captionLang:'zh-Hans'}) {
  const context = vm.createContext({}, {codeGeneration:{strings:false, wasm:false}});
  vm.runInContext(`
    const $request={url:"https://youtubei.googleapis.com/youtubei/v1/${path}", headers:{"user-agent":"youtube"}};
    const $response={body:Uint8Array.from(${JSON.stringify(bytes)})};
    const results=[], $done=x=>results.push(x?.body?[...x.body]:null);
    const $argument=${JSON.stringify(JSON.stringify(args))}, $persistentStore={read(){return null},write(){return true}};
    const console={log(){}};
    let network=false;
    const $httpClient=new Proxy({}, {get(){network=true;throw Error("No network")}});
  `,context);
  script.runInContext(context,{timeout:1000});
  const [results,network]=JSON.parse(vm.runInContext(
    'JSON.stringify([results,network])',context,{timeout:500}));
  assert.equal(network,false);
  assert.equal(results.length,1);
  return results[0];
}
function varint(n) {
  const a=[];
  while(n>127){a.push((n%128)+128);n=Math.floor(n/128)}
  return a.concat(n);
}
function field(n,bytes=[]) {
  return [...varint(n*8+2),...varint(bytes.length),...bytes];
}
function fields(bytes) {
  let i=0;
  const out={};
  function read() {
    let v=0,k=0,b;
    do{assert(i<bytes.length && k<=35);b=bytes[i++];v+=(b&127)*(2**k);k+=7}while(b&128);
    return v;
  }
  while(i<bytes.length){
    const tag=read();
    assert.equal(tag%8,2);
    const len=read();
    assert(i+len<=bytes.length);
    out[tag>>3]=bytes.slice(i,i+len);
    i+=len;
  }
  return out;
}
const player=[...field(2),...field(7),...field(68),...field(190,[1,2,3])];
function verify(result) {
  const f=fields(result);
  assert(!f[7] && !f[68]);
  assert.deepEqual(f[190],[1,2,3]);
}
verify(run("player",player));
verify(fields(fields(run("get_watch",field(1,field(2,player))))[1])[2]);
const short=flag=>field(2,field(1,field(139608561,field(16,[8,flag]))));
const normal=short(0);
const result=run("reel/reel_watch_sequence",[...short(1),...normal]);
assert.deepEqual(fields(fields(fields(result)[2])[1])[139608561],field(16,[]));
assert(result.length<=normal.length);
assert.equal(run("player",[255,255]),null);
for(const name of ["browse","next","search"]) assert.equal(run(name,[]),null);
// Use the actual script on a player with a source subtitle and a long unknown field.
const txt=t=>Array.from(Buffer.from(t));
const track=field(1,[...field(1,txt("https://www.youtube.com/api/timedtext?lang=en&v=test")),...field(4,txt("en"))]);
const captions=field(10,field(51621377,[...track,...field(2)]));
const withTrack=[...player,...captions];
const mapped=run("player",withTrack);
verify(mapped);
assert(Buffer.from(mapped).includes(Buffer.from("&tlang=zh-Hans")));
assert(!Buffer.from(run("player",withTrack,{captionLang:"off"})).includes(Buffer.from("&tlang=")));
const tab=id=>field(1,field(117501096,field(1,txt(id))));
const guide=field(4,field(117866661,["FEshorts","FEuploads","FEhome"].flatMap(tab)));
const nav=Buffer.from(run("guide",guide,{blockShorts:true,blockUpload:false,blockImmersive:false}));
assert(!nav.includes('FEshorts') && nav.includes('FEhome') && nav.includes('FEuploads'));
console.log("PASS");
