// Explicit DOM/device doubles for recorder lifecycle. No browser, speech, network or model.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const sourceCode = fs.readFileSync(path.join(__dirname,'../src/bhasha_bridge/static/speech.js'),'utf8');

function harness({denied=false,unsupported=false,deferred=false,deferredModule=false,recognizeResponse=null,fetchHandler=null}={}) {
  const elements = new Map(), events = new Map(), blobs = [], revoked = [];
  const resources = {stopped:0,closed:0,calls:0,processor:null,resolve:null,resolveModule:null};
  function element(id) {
    if (!elements.has(id)) elements.set(id,{id,value:'',checked:false,disabled:false,hidden:false,textContent:'',files:[],listeners:{},
      addEventListener(name,fn){this.listeners[name]=fn;},replaceChildren(){},appendChild(){},pause(){},load(){},removeAttribute(){}});
    return elements.get(id);
  }
  element('audio-permission').checked=true; element('audio-kind').value='fictional-consented';
  const media={getTracks:()=>[{stop(){resources.stopped++;}}]};
  class Context {
    constructor(){this.sampleRate=16000;this.state='running';this.destination={};this.audioWorklet={addModule:async()=>{
      if(deferredModule)return new Promise(resolve=>{resources.resolveModule=resolve;});
    }};}
    async resume(){} async close(){this.state='closed';resources.closed++;}
    createMediaStreamSource(){return {connect(){},disconnect(){}};}
    createGain(){return {gain:{value:1},connect(){},disconnect(){}};}
  }
  class Processor {constructor(){this.port={onmessage:null};resources.processor=this;}connect(){}disconnect(){} }
  const getUserMedia=async()=>{
    resources.calls++;
    if(denied)throw Object.assign(new Error('EXPLICIT TEST DENIAL'),{name:'NotAllowedError'});
    if(deferred)return new Promise(resolve=>{resources.resolve=()=>resolve(media);});
    return media;
  };
  const sandbox={document:{getElementById:element,createElement:()=>element('new-li')},
    window:{AudioContext:unsupported?undefined:Context,AudioWorkletNode:unsupported?undefined:Processor,addEventListener:(name,fn)=>events.set(name,fn)},
    navigator:{mediaDevices:{getUserMedia}},AudioContext:Context,AudioWorkletNode:Processor,
    Blob,ArrayBuffer,DataView,Float32Array,AbortController,URL:{createObjectURL(blob){blobs.push(blob);return 'blob:explicit-test';},revokeObjectURL(url){revoked.push(url);}},
    fetch:async(url,options)=>{
      if(fetchHandler)return fetchHandler(url,options);
      if(recognizeResponse && url==='/api/speech/transcribe')return {ok:true,json:async()=>recognizeResponse};
      throw Error('Unexpected network in explicit recorder test');}};
  vm.runInNewContext(sourceCode,sandbox);
  return {element,resources,blobs,revoked,async click(id){await element(id).listeners.click();},async emit(id,event){await element(id).listeners[event]();},events};
}

test('permission denial and unsupported capture retain WAV fallback',async()=>{
  for(const options of [{denied:true},{unsupported:true}]){
    const h=harness(options);await h.click('record-start');
    assert.match(h.element('speech-status').textContent,/denied|does not support/);
    assert.equal(h.element('speech-wav').disabled,false);
    assert.equal(h.blobs.length,0);
  }
});

test('consent gate prevents any microphone request',async()=>{
  const h=harness();h.element('audio-permission').checked=false;
  await h.click('record-start');assert.equal(h.resources.calls,0);
  assert.match(h.element('speech-status').textContent,/consent/);
});

test('PCM capture encodes WAV, stops tracks, previews, and revokes on discard',async()=>{
  const h=harness();await h.click('record-start');
  assert.equal(h.element('record-stop').disabled,false);
  // Non-speech signal only: never sent to inference or represented as real speech.
  h.resources.processor.port.onmessage({data:new Float32Array([.1,-.1,.5,-.5])});
  await h.click('record-stop');
  await new Promise(resolve=>setImmediate(resolve)); // Stop handler finishes asynchronous device cleanup.
  const bytes=await h.blobs[0].arrayBuffer(),view=new DataView(bytes);
  assert.equal(Buffer.from(bytes).subarray(0,4).toString(),'RIFF');
  assert.equal(view.getUint32(24,true),16000);assert.equal(view.getUint16(22,true),1);
  assert.equal(view.getUint16(34,true),16);assert.equal(view.getUint32(40,true),8);
  assert.equal(h.resources.stopped,1);assert.equal(h.resources.closed,1);
  assert.equal(h.element('speech-preview').hidden,false);
  assert.equal(h.element('speech-transcribe').disabled,false);
  await h.click('speech-discard');assert.equal(h.revoked.length,1);
  assert.equal(h.element('speech-preview').hidden,true);assert.equal(h.element('speech-transcribe').disabled,true);
});

test('discard during permission request stops a late-acquired stream',async()=>{
  const h=harness({deferred:true});const pending=h.click('record-start');
  await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-discard');h.resources.resolve();await pending;
  assert.equal(h.resources.stopped,1);assert.equal(h.blobs.length,0);
  assert.equal(h.element('record-stop').disabled,true);
});

test('discard while worklet is loading immediately releases the microphone',async()=>{
  const h=harness({deferredModule:true});const pending=h.click('record-start');
  await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-discard');
  assert.ok(h.resources.stopped>=1);assert.equal(h.resources.closed,1);
  h.resources.resolveModule();await pending;
  assert.equal(h.blobs.length,0);assert.equal(h.element('record-stop').disabled,true);
});

test('capture automatically caps audio at 30 seconds',async()=>{
  const h=harness();await h.click('record-start');
  h.resources.processor.port.onmessage({data:new Float32Array(16000*31)});
  await new Promise(resolve=>setImmediate(resolve));
  const bytes=await h.blobs[0].arrayBuffer();
  assert.equal(new DataView(bytes).getUint32(40,true),16000*30*2);
  assert.equal(h.resources.stopped,1);assert.equal(h.element('record-stop').disabled,true);
});

test('processing releases raw audio and retains only the explicit transcript double',async()=>{
  const h=harness({recognizeResponse:{turn_id:'explicit-test-turn',revision:0,transcript:'EXPLICIT TRANSCRIPT DOUBLE ಕನ್ನಡ',
    asr_transcript:'EXPLICIT TRANSCRIPT DOUBLE ಕನ್ನಡ',timing:{inference_seconds:.1},state:'awaiting_transcript_confirmation',translation:null}});
  await h.click('record-start');h.resources.processor.port.onmessage({data:new Float32Array([.1,-.1])});
  await h.click('record-stop');await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-transcribe');
  assert.equal(h.element('speech-preview').hidden,true);assert.equal(h.element('save-recording').hidden,true);
  assert.equal(h.element('speech-transcribe').disabled,true);assert.equal(h.revoked.length,1);
  assert.match(h.element('speech-transcript').value,/EXPLICIT TRANSCRIPT DOUBLE/);
  assert.equal(h.element('speech-confirm').disabled,false);
  assert.equal(h.element('speech-translation').value,'');
});

test('transcript edit during pending translation invalidation clears translation and queues transcript invalidation',async()=>{
  let resolveFirst;const calls=[];
  const h=harness({fetchHandler:async(url,options)=>{
    const body=options?.body&&typeof options.body==='string'?JSON.parse(options.body):null;
    calls.push({url,body});
    if(url==='/api/speech/transcribe')return {ok:true,json:async()=>({turn_id:'t1',revision:0,transcript:'KN',asr_transcript:'KN',timing:{inference_seconds:.1},state:'awaiting_transcript_confirmation',translation:null})};
    if(url==='/api/speech/t1/translate')return {ok:true,json:async()=>({turn_id:'t1',revision:1,transcript:'KN',asr_transcript:'KN',timing:{inference_seconds:.1},state:'awaiting_translation_review',translation:{translation:'HI',warnings:[],matched_terms:[],mode:'baseline',timing:{inference_seconds:.1}}})};
    if(url==='/api/speech/t1/invalidate'&&body.scope==='translation')return new Promise(resolve=>{resolveFirst=()=>resolve({ok:true,json:async()=>({turn_id:'t1',revision:2,transcript:'KN',state:'awaiting_translation_review',translation:{translation:'HI'}})});});
    if(url==='/api/speech/t1/invalidate'&&body.scope==='transcript')return {ok:true,json:async()=>({turn_id:'t1',revision:3,transcript:'KN EDITED',state:'awaiting_transcript_confirmation',translation:null})};
    throw Error('Unexpected fetch: '+url);
  }});
  await h.click('record-start');h.resources.processor.port.onmessage({data:new Float32Array([.1,-.1])});
  await h.click('record-stop');await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-transcribe');
  await h.click('speech-confirm');
  assert.equal(h.element('speech-translation').value,'HI');
  h.element('speech-translation').value='HI EDITED';
  void h.emit('speech-translation','input');
  h.element('speech-transcript').value='KN EDITED';
  void h.emit('speech-transcript','input');
  assert.equal(h.element('speech-translation').value,'');
  assert.equal(h.element('speech-review').disabled,true);
  resolveFirst();
  await new Promise(resolve=>setImmediate(resolve));
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(calls.filter(c=>c.url.endsWith('/invalidate')).length,2);
  assert.equal(calls.at(-1).body.scope,'transcript');
  assert.equal(calls.at(-1).body.revision,2);
  assert.equal(h.element('speech-review').disabled,true);
  assert.equal(h.element('speech-confirm').disabled,false);
});

test('switching speech direction to hi-kn sends X-Audio-Language hi and updates labels',async()=>{
  let sentHeaders=null;
  const h=harness({fetchHandler:async(url,options)=>{
    if(url==='/api/speech/transcribe'){sentHeaders=options.headers;return {ok:true,json:async()=>({turn_id:'hi1',revision:0,source:'hi',target:'kn',transcript:'हिन्दी',asr_transcript:'हिन्दी',timing:{inference_seconds:.1},state:'awaiting_transcript_confirmation',translation:null})};}
    throw Error('Unexpected fetch: '+url);
  }});
  h.element('speech-direction').value='hi-kn';
  await h.emit('speech-direction','change');
  assert.match(h.element('record-start').textContent,/Hindi/);
  assert.match(h.element('speech-confirm').textContent,/Kannada/);
  await h.click('record-start');h.resources.processor.port.onmessage({data:new Float32Array([.1,-.1])});
  await h.click('record-stop');await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-transcribe');
  assert.equal(sentHeaders['X-Audio-Language'],'hi');
});

test('speech-play requires reviewed state and invalidates audio on translation edit',async()=>{
  const h=harness({fetchHandler:async(url,options)=>{
    if(url==='/api/speech/transcribe')return {ok:true,json:async()=>({turn_id:'t1',revision:0,source:'kn',target:'hi',transcript:'KN',asr_transcript:'KN',timing:{inference_seconds:.1},state:'awaiting_transcript_confirmation',translation:null})};
    if(url==='/api/speech/t1/translate')return {ok:true,json:async()=>({turn_id:'t1',revision:1,source:'kn',target:'hi',transcript:'KN',asr_transcript:'KN',timing:{inference_seconds:.1},state:'awaiting_translation_review',translation:{translation:'HI',warnings:[],matched_terms:[],mode:'baseline',timing:{inference_seconds:.1}}})};
    if(url==='/api/speech/t1/review')return {ok:true,json:async()=>({turn_id:'t1',revision:2,source:'kn',target:'hi',transcript:'KN',state:'reviewed_for_communication',reviewed_translation:'HI'})};
    if(url==='/api/speech/t1/synthesize')return {ok:true,blob:async()=>new Blob(['RIFF'],{type:'audio/wav'})};
    if(url==='/api/speech/t1/invalidate')return {ok:true,json:async()=>({turn_id:'t1',revision:3,source:'kn',target:'hi',transcript:'KN',state:'awaiting_translation_review',translation:{translation:'HI'}})};
    throw Error('Unexpected fetch: '+url);
  }});
  h.element('speech-play').dataset={ttsConfigured:'true'};
  await h.click('record-start');h.resources.processor.port.onmessage({data:new Float32Array([.1,-.1])});
  await h.click('record-stop');await new Promise(resolve=>setImmediate(resolve));
  await h.click('speech-transcribe');
  assert.equal(h.element('speech-play').disabled,true);
  await h.click('speech-confirm');
  assert.equal(h.element('speech-play').disabled,true);
  await h.click('speech-review');
  assert.equal(h.element('speech-play').disabled,false);
  await h.click('speech-play');
  assert.equal(h.element('speech-output-audio').hidden,false);
  assert.equal(h.element('speech-output-audio').src,'blob:explicit-test');
  h.element('speech-translation').value='HI EDITED';
  await h.emit('speech-translation','input');
  assert.equal(h.element('speech-output-audio').hidden,true);
  assert.equal(h.element('speech-play').disabled,true);
});
