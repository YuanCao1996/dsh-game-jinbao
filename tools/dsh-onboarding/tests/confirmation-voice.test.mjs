import test from 'node:test';
import assert from 'node:assert/strict';
import {initialOverlayState,overlayView,applyOverlayEvent} from '../overlay-state.mjs';

test('确认提示进入播报队列并标记为急停语音',()=>{
 const now=Date.now();
 const state=initialOverlayState();
 Object.assign(state,{game:'lol',match:'m',matchStartedAt:now-5000,at:now-100});
 applyOverlayEvent(state,{game:'lol',match:'m',at:now,kind:'confirmation-prompt',broadcast:'刚才选了哪个海克斯？在悬浮窗里点一下确认。',priority:2},'coach_broadcasts.jsonl');
 const view=overlayView(state);
 const item=view.playback.find(row=>/刚才选了/.test(row.text));
 assert.ok(item,'confirmation prompt must reach the playback queue');
 assert.equal(item.urgentSpeech,true,'it must be marked urgent so TTS interrupts instead of dropping');
 assert.ok(!(view.revokedPlayback??[]).some(text=>/刚才选了/.test(text)));
});