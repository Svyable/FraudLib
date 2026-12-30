// Exhaust all 0–3 combinations of the six relevant eligibility totals.
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const code=fs.readFileSync('docs/network.js','utf8');
const scope={};
vm.runInNewContext(code.slice(0,code.indexOf('let db,'))+code.slice(code.indexOf('function portfolio('),code.indexOf('let pairState')),scope);
test('every feasible journal pair agrees with exhaustive per-unit splits',()=>{
  for(let i=0;i<4096;i++){
    const gs=[];let possible=new Set([0]);
    [1,2,3,5,6,7].forEach((mask,j)=>{
      const amount=(i>>(2*j))&3;
      const papers=[1,2,4].filter(bit=>mask&bit).map(bit=>({journal:bit===1?'A':bit===2?'B':'C'}));
      gs.push({key:'test',id:String(j),papers,amount:'0.0'+amount});
      for(let z=0;z<amount;z++){
        const after=new Set();
        for(const v of possible){
          if(mask&1)after.add(v+32);
          if(mask&2)after.add(v+1);
          if(mask&4)after.add(v);
        }
        possible=after;
      }
    });
    const model=scope.portfolio(gs,'A','B',false);
    const actual=new Set();
    for(let x=model.la;x<=model.ha;x++){
      const [min,max]=scope.interval(model,x);
      assert.ok(min<=max);
      for(let y=min;y<=max;y++)actual.add(x*32+y);
    }
    assert.deepEqual(actual,possible);
    assert.equal(possible.has(model.ha*32+model.hb),model.overlap===0);
  }
});
test('repeated journal links, unclassified outputs and optional outside uses',()=>{
  const row={id:'1',key:'x',amount:'10.00',papers:['A','A','B'].map(journal=>({journal}))};
  assert.deepEqual([...scope.interval(scope.portfolio([row],'A','B',false),700)],[300,300]);
  assert.deepEqual([...scope.interval(scope.portfolio([row],'A','B',true),700)],[0,300]);
  row.papers.push({journal:''});
  assert.deepEqual([...scope.interval(scope.portfolio([row],'A','B',false),700)],[0,300]);
  assert.throws(()=>scope.portfolio([row,row],'A','B',false));
  assert.throws(()=>scope.portfolio([row],'A','A',false));
});
