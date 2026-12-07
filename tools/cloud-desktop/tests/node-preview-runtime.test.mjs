import test from 'node:test';
import assert from 'node:assert/strict';
import {createNodePreviewRuntime} from '../node-preview-runtime.mjs';

test('disabled preview constructs no collector or node',()=>{
 assert.equal(createNodePreviewRuntime({collectorFactory:()=>assert.fail(),nodeFactory:()=>assert.fail()}),null);
});

test('opt-in preview routes only manual cloud chat and closes both owned agents',async()=>{
 const calls=[];
 const collector={tick:async()=>{calls.push('tick');},status:()=>({state:'idle'}),binding:async(game,match)=>{calls.push(['binding',game,match]);return {game,match};},close:async()=>{calls.push('collector-close');}};
 const runtime=createNodePreviewRuntime({enabled:true,collectorFactory:options=>{assert.equal(options.enabled,true);return collector;},nodeFactory:options=>({ask:async request=>{assert.deepEqual(await options.getBinding(request),{game:'lol',match:'one'});calls.push('node');return 'node';},close:async()=>{calls.push('node-close');}})});
 const legacy={ask:async()=>{calls.push('legacy');return 'legacy';},close:async()=>{calls.push('legacy-close');}};
 const wrapped=runtime.wrap(legacy);await runtime.tick();
 assert.equal(await wrapped.ask({game:'lol',match:'one',topic:'chat'}),'node');
 assert.equal(await wrapped.ask({game:'lol',match:'one',topic:'advice',automatic:true}),'legacy');
 await wrapped.close();await runtime.close();
 assert.deepEqual(calls,['tick',['binding','lol','one'],'node','legacy','node-close','legacy-close','collector-close']);
});
