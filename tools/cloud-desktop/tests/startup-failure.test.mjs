import test from 'node:test';
import assert from 'node:assert/strict';
import {startupFailure} from '../entry.mjs';
test('startup diagnostics preserve actionable code and filename without paths or secrets',()=>{
 const details=startupFailure("Error: EPERM: operation not permitted, open 'C:\\private\\settings-link.txt'\n secret-token-value",1);
 assert.deepEqual(details,{code:'EPERM',file:'settings-link.txt',exitCode:1});
 assert.doesNotMatch(JSON.stringify(details),/private|secret-token-value/);
 assert.deepEqual(startupFailure('arbitrary private error',null),{code:'STARTUP_FAILED',file:null,exitCode:null});
});
