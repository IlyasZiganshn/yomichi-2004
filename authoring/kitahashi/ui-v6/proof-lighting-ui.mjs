import {strict as a} from 'node:assert';
import fs from 'node:fs';
import {parseLightingTime,validateAvailableProfiles,modeDestination} from './lighting/lighting-selector.mjs';
const profiles=['day','evening','night'].map(id=>JSON.parse(fs.readFileSync(new URL('../lighting-v6/'+id+'/lighting-profile.json',import.meta.url),'utf8')));
// Test-only fixture values: never written as availability, never fed to a live UI.
const testRows=profiles.map(p=>({id:p.kind,href:{day:'./',evening:'evening/',night:'night/'}[p.kind],status:'PASS',localTime:p.localTime,profileSHA256:'a'.repeat(64),nativeReceiptSHA256:'b'.repeat(64),opticalManifestSHA256:'c'.repeat(64),qaReportSHA256:'d'.repeat(64)})),testRegistry={version:1,default:'day',profiles:testRows};
let checks=[];
for(const p of profiles){let t=parseLightingTime(p.localTime);a.ok(t);a.equal(t.dateLabel,'16 августа 2004');a.equal(t.weekday,'月曜日');a.equal(t.clock,{day:'14:30',evening:'18:20',night:'22:00'}[p.kind]);checks.push(p.kind+' exact date, clock and weekday')}
a.deepEqual(validateAvailableProfiles(null,profiles[0]),[]);checks.push('missing registry no modes');
a.deepEqual(validateAvailableProfiles({...testRegistry,profiles:[testRows[0]]},profiles[0]).map(x=>x.id),['day']);checks.push('one verified day leaves selector hidden');
a.deepEqual(validateAvailableProfiles(testRegistry,profiles[1]).map(x=>x.id),['day','evening','night']);checks.push('fixture complete row schema');
a.deepEqual(validateAvailableProfiles({...testRegistry,profiles:[testRows[0],{...testRows[1],status:'SOURCE_PATCHED'}]},profiles[0]),[]);checks.push('reject source-only row');
a.deepEqual(validateAvailableProfiles({...testRegistry,profiles:[testRows[0],{...testRows[1],qaReportSHA256:''}]},profiles[0]),[]);checks.push('reject incomplete QA proof');
a.deepEqual(validateAvailableProfiles({...testRegistry,profiles:[testRows[0],{...testRows[1],href:'https://example.invalid/'}]},profiles[0]),[]);checks.push('reject external href');
a.deepEqual(validateAvailableProfiles({...testRegistry,profiles:[{...testRows[0],localTime:'2004-08-16T00:00:00+09:00'}]},profiles[0]),[]);checks.push('reject profile-time mismatch');
a.equal(modeDestination('https://ilyasziganshn.github.io/yomichi-2004/','./',testRows[1]),'https://ilyasziganshn.github.io/yomichi-2004/evening/');
a.equal(modeDestination('https://ilyasziganshn.github.io/yomichi-2004/night/','../',testRows[0]),'https://ilyasziganshn.github.io/yomichi-2004/');
a.equal(modeDestination('https://ilyasziganshn.github.io/yomichi-2004/evening/','../',testRows[2]),'https://ilyasziganshn.github.io/yomichi-2004/night/');
a.equal(modeDestination('https://ilyasziganshn.github.io/yomichi-2004/','./',{id:'night',href:'https://external.invalid'}),null);checks.push('safe same-origin independent page URLs');
for(const value of ['2004-02-30T14:30:00+09:00','2004-08-16T99:00:00+09:00','2004-08-16T14:30:00Z'])a.equal(parseLightingTime(value),null);
checks.push('malformed dates/timezones rejected');
console.log(JSON.stringify({status:'PASS',checks,actualSourceProfileTimes:profiles.map(x=>({id:x.kind,time:x.localTime})),testRegistryOnly:true,exposedRealModes:[]},null,2));
