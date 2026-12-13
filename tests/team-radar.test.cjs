const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const radar=require('../team-radar.js'),data=JSON.parse(fs.readFileSync('radar-stats.json','utf8'));
test('six published metrics contain exactly twenty distinct J3 clubs',()=>{
 assert.ok(radar.validate(data));const rows=radar.rows(data,'熊本');assert.equal(rows.length,6);assert.deepEqual(rows.map(r=>r.key),['goals','shots','crosses','throughPasses','chancesCreated','aptSeconds']);assert.ok(rows.every(r=>Number.isFinite(r.focus)&&Number.isFinite(r.other)));
 const html=fs.readFileSync('index.html','utf8');assert.ok(html.indexOf('id="dashTeamRadar"')>html.indexOf('id="dashRemaining"'));assert.ok(html.indexOf('id="dashTeamRadar"')<html.indexOf('id="dashPointsRace"'));
});
test('invalid or regressing-scope data cannot masquerade as current J3 values',()=>{
 const bad=structuredClone(data);bad.metrics[0].values.pop();assert.equal(radar.validate(bad),false);bad.metrics[0].values.push(bad.metrics[0].values[0]);assert.equal(radar.validate(bad),false);
 for(const change of [{season:'2025'},{verified:false},{checkedAt:'2099-01-01'}])assert.equal(radar.validate({...data,...change}),false);
 const different=structuredClone(data);different.metrics[0].metric='other';assert.equal(radar.validate(different),false);
});
test('league mean and maximum are independent of opponent; zero is real; APT uses seconds',()=>{
 const a=radar.rows(data,'熊本'),b=radar.rows(data,'福島');a.forEach((r,i)=>{assert.equal(r.mean,b[i].mean);assert.equal(r.maximum,b[i].maximum);assert.equal(r.score(r.focus),b[i].score(b[i].focus));assert.equal(r.mean,data.metrics[i].values.reduce((s,v)=>s+v.value,0)/20)});
 const z=structuredClone(data);z.metrics[0].values.forEach(v=>v.value=0);const row=radar.rows(z,'')[0];assert.equal(row.score(row.focus),0);assert.equal(row.rank(0),1);assert.equal(row.other,null);assert.equal(radar.format('aptSeconds',3195),'53:15');
 const svg=radar.graphic(a,'熊本');assert.match(svg,/data-series="mean"/);assert.doesNotMatch(radar.graphic(a,'熊本',false,false),/data-series="mean"|data-series="other"/);assert.doesNotMatch(svg,/NaN|スプリント|デュエル/);
});
test('future selector excludes finished, postponed, cancelled and wrong season',()=>{
 const calendar={verified:true,season:'2026/27',matches:[{id:'1',date:'2027-02-20',home:'北九州',away:'熊本',status:'scheduled'},{id:'2',date:'2027-02-21',home:'北九州',away:'福島',status:'scheduled'},{id:'3',date:'2027-02-22',home:'北九州',away:'奈良',status:'postponed'},{id:'4',date:'2027-02-23',home:'北九州',away:'琉球',status:'cancelled'}]};
 assert.deepEqual(radar.future({calendar,games:[['北九州','熊本',1,0]]},Date.parse('2027-02-19')).map(f=>f.id),['2']);assert.deepEqual(radar.future({calendar:{...calendar,season:'2025'},games:[]}),[]);
});
