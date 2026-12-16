#!/usr/bin/env python3
"""Provider-free v3 Prepared editor checks against real isolated HTTP/persistence.

PLAYWRIGHT_MODULE points to an installed playwright-core; CHROMIUM_EXECUTABLE to
the installed agent-browser Chrome. Uses the existing synthetic fixture only.
"""

from personal_correction_approval import run_checks

CHECKS = r"""
const {chromium}=require(process.env.PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,
    executablePath:process.env.CHROMIUM_EXECUTABLE});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
    page.setDefaultTimeout(6000);
    await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{
      value:{writeText:async text=>{window.fixtureCopied=text;}}
    }));
    const errors=[], writes=[], candidates=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{
      if(r.method()==='POST' && r.url().endsWith('/episodes'))writes.push(JSON.parse(r.postData()));
      if(r.url().endsWith('/candidates'))candidates.push(JSON.parse(r.postData()));
    });
    await page.goto(process.argv[1]);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='unchanged');
    assert.equal(await page.getByRole('note',{name:/^Development /}).count(),1);
    const original='🧭 send umber parcel; umber parcel on fries day';
    await page.fill('#original-text',original);
    assert.equal(await page.inputValue('#prepared-text'),original);
    assert.equal(await page.locator('#prepared-text').getAttribute('readonly'),null);
    async function splice(start,end,text){
      await page.locator('#prepared-text').focus();
      await page.locator('#prepared-text')
        .evaluate((e,[s,t])=>e.setSelectionRange(s,t),[start,end]);
      await page.keyboard.insertText(text);
    }
    // Correctly-spelled synthetic recognition substitution at the second occurrence.
    const second=original.lastIndexOf('umber');
    await splice(second,second+5,'amber');
    const rows=page.locator('.prepared-correction-row');
    await rows.first().waitFor();
    assert.equal(await rows.count(),1);
    assert.equal(writes.length,0);
    const check=rows.first().locator('input[type=checkbox]').first();
    assert(await check.isDisabled(),'ambiguous manual intent requires designation');
    await rows.first().locator('summary').click();
    await rows.first().getByLabel('Correction intent').selectOption('recognition');
    assert(await check.isChecked());
    // Check/uncheck and location are independent of applying or saving.
    const corrected=await page.inputValue('#prepared-text');
    await page.click('#uncheck-corrections');
    assert.equal(await page.inputValue('#prepared-text'),corrected);
    await page.click('#check-corrections');
    await rows.first().locator('.smart-repair-item').click();
    assert.deepEqual(await page.locator('#prepared-text')
      .evaluate(e=>[e.selectionStart,e.selectionEnd]),[second,second+5]);
    assert.equal(writes.length,0);
    await page.click('#save-corrections');
    await page.waitForFunction(()=>
      document.querySelector('#prepared-save-state').textContent.includes('unknown'));
    assert.equal(writes.length,1);
    assert.equal(writes[0].correction_contract_version,'personal-correction-v3');
    assert.equal(writes[0].original_text,original);
    assert.equal(writes[0].mappings.length,1);
    assert.equal(writes[0].mappings[0].occurrences[0].source_layer,'starting_prepared');
    assert.equal(writes[0].mappings[0].occurrences[0].source_range.start,second-1); // astral prefix
    assert.equal('current_prepared_text' in writes[0],false);
    // Navigation must preserve the exact pending approval and reviewed passage.
    await page.click('#nav-corrections');await page.waitForLoadState('networkidle');
    await page.click('#nav-settings');await page.click('#nav-workspace');
    assert.equal(await page.inputValue('#prepared-text'),corrected);
    assert(await page.locator('#retry-corrections').isVisible());
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>
      document.querySelector('#prepared-save-state').textContent.startsWith('Saved selected'));
    assert.deepEqual(writes[1],writes[0]);
    const receipt=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+writes[0].approval_id)).json();
    assert.equal(receipt.approval.original_text,original);
    assert.equal(receipt.approval.mappings[0].reusable_intended_text,'amber');
    assert.equal(await page.inputValue('#prepared-text'),corrected);
    // A contiguous revision proposes only its saved ancestor, requiring named confirmation.
    await splice(second,second+5,'ochre');
    await page.waitForFunction(()=>document.querySelector(
      '.prepared-correction-row .smart-repair-item')?.textContent==='umber → ochre');
    if(!await rows.first().locator('details').evaluate(e=>e.open)) {
      await rows.first().locator('summary').click();
    }
    const target=rows.first().getByLabel('Replacement target');
    assert.equal(await target.inputValue(),receipt.approval.mappings[0].entry_id);
    assert(await check.isDisabled());
    assert((await rows.first().textContent()).includes('old item remains active until success'));
    for(const width of [1280,1440]){
      await page.setViewportSize({width,height:1000});
      await page.click('#layout-side-by-side');
      assert(await rows.first().locator('details').evaluate(e=>e.scrollWidth<=e.clientWidth+1),
        'expanded anchor and named preview must wrap in the desktop sidebar');
      assert(await page.locator('#smart-repair-review')
        .evaluate(e=>e.scrollWidth<=e.clientWidth+1));
    }
    await page.click('#layout-stacked');
    await rows.first().getByLabel('Confirm named replacement').check();
    await check.check(); await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    const replacement=writes.at(-1);
    assert.equal(replacement.mappings[0].replacement.expected_entry_revision,1);
    assert.equal(replacement.mappings[0].replacement.confirmed_old.reusable_intended_text,'amber');
    const replaced=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+replacement.approval_id)).json();
    assert.equal(replaced.approval.mappings[0].entry_id,receipt.approval.mappings[0].entry_id);
    assert.equal(replaced.approval.mappings[0].saved_entry_revision,2);
    assert.equal(replaced.profile.enabled,receipt.profile.enabled);
    // Freeze a real committed Save while continuing to type. Its late receipt cannot attach.
    await splice(second,second+5,'azure');
    await page.waitForFunction(()=>document.querySelector(
      '.prepared-correction-row .smart-repair-item')?.textContent==='umber → azure');
    if(!await rows.first().locator('details').evaluate(e=>e.open)) {
      await rows.first().locator('summary').click();
    }
    await target.selectOption(''); await check.check();
    let release,entered,finished;
    const gate=new Promise(r=>release=r), waiting=new Promise(r=>entered=r);
    const done=new Promise(r=>finished=r);
    await page.route('**/api/personal-corrections/episodes',async route=>{
      const response=await route.fetch(); assert.equal(response.status(),201);
      entered(); await gate; await route.fulfill({response}); finished();
    });
    await page.click('#save-corrections'); await waiting;
    const beforeLate=await page.inputValue('#prepared-text');
    await splice(beforeLate.length,beforeLate.length,'!');
    const afterLate=await page.inputValue('#prepared-text');
    release(); await done; await page.waitForLoadState('networkidle');
    assert.equal(await page.inputValue('#prepared-text'),afterLate);
    assert(!(await page.locator('#prepared-save-state').textContent())
      .startsWith('Saved selected'));
    assert(await page.locator('#retry-corrections').isHidden());
    await page.unroute('**/api/personal-corrections/episodes');
    // Saving does not clear dirty ownership. Cancel Original/Clear before mutation.
    page.once('dialog',d=>d.dismiss()); await page.click('#clear-text');
    assert.equal(await page.inputValue('#prepared-text'),afterLate);
    await page.locator('#original-text').focus();
    await page.locator('#original-text').evaluate(e=>e.setSelectionRange(2,2));
    page.once('dialog',d=>d.dismiss()); await page.keyboard.insertText('changed');
    assert.equal(await page.inputValue('#original-text'),original);
    assert.equal(await page.inputValue('#prepared-text'),afterLate);
    // Whole-selected replacement, even identical Original, is a fresh passage without a prompt.
    const beforeBinding=candidates.at(-1).binding;
    await page.locator('#original-text').focus();
    await page.locator('#original-text').evaluate(e=>e.select());
    await page.keyboard.insertText(original);
    await page.waitForFunction(t=>document.querySelector('#prepared-text').value===t,original);
    await page.waitForResponse(r=>r.url().endsWith('/candidates'));
    assert.notEqual(candidates.at(-1).binding.passage_id,beforeBinding.passage_id);
    assert.equal(await rows.count(),0);
    // Empty Prepared is empty Outgoing, not Original fallback; whitespace is exact.
    await page.fill('#prepared-text','');
    await page.waitForFunction(async()=>{
      const s=await (await fetch('/api/outgoing-state')).json();
      return s.outgoing_kind==='empty'&&s.outgoing_text==='';
    });
    await page.fill('#prepared-text','  \n');
    await page.waitForFunction(async()=>{
      const s=await (await fetch('/api/outgoing-state')).json();return s.outgoing_text==='  \n';
    });
    await page.click('#copy-outgoing');
    assert.equal(await page.evaluate(()=>window.fixtureCopied),'  \n');
    assert.equal(writes.length,4);
    await page.click('#nav-corrections');
    await page.fill('#approval-uuid',writes.at(-1).approval_id);
    await page.locator('#approval-lookup button').click();
    await page.waitForFunction(()=>
      document.querySelector('#approval-detail').textContent.includes('umber'));
    assert.equal(await page.inputValue('#prepared-text'),'  \n');

    // Further lanes do not save: isolate failure, intent, anchors, limits and races.
    await page.click('#nav-settings'); await page.uncheck('#warn-discard');
    await page.click('#nav-workspace');
    async function fresh(text){
      await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
      await page.keyboard.insertText(text);
      await page.waitForFunction(t=>document.querySelector('#prepared-text').value===t,text);
      await page.waitForLoadState('networkidle');
    }
    async function details(row){
      if(!await row.locator('details').evaluate(e=>e.open)) await row.locator('summary').click();
    }
    await page.route('**/personal-corrections/candidates',route=>
      route.fulfill({status:503,json:{detail:{private:'never echo this'}}}));
    await fresh('send umber parcel'); await splice(5,10,'amber');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
      .textContent.startsWith('Review unavailable'));
    assert.equal(await page.inputValue('#prepared-text'),'send amber parcel');
    assert(await page.isDisabled('#save-corrections'));
    assert(!(await page.locator('#smart-repair-note').textContent()).includes('never echo'));
    await page.unroute('**/personal-corrections/candidates');

    // A generated repair, an independent manual edit and later explicit Accept.
    const mixedOriginal='umber parcel; umber parcel on fries day';
    await fresh(mixedOriginal);
    await page.route('**/api/cleanup',route=>route.fulfill({json:{
      status:'prepared',prepared_text:'amber parcel; umber parcel on fries day',
      correction_mode:'smart',provider:'synthetic',model:'synthetic',attempts:[],
      lexical_repairs:[{operation:'replacement',queue_position:1,
        original_span:{start:0,end:5,text:'umber'},prepared_span:{start:0,end:5,text:'amber'},
        context:'amber parcel',inspection_reason:'Synthetic recognition substitution'}],
      findings_status:'complete',findings:[{
        original_span:{start:30,end:39,text:'fries day'},
        prepared_span:{start:30,end:39,text:'fries day'},
        reason:'Synthetic intended-text hypothesis',alternatives:['Friday']}],
    }}));
    await page.locator('#original-text').dispatchEvent('input');
    await page.locator('.prepared-finding-row').waitFor();
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===1);
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.locator('.prepared-finding-row input').isDisabled());
    await page.locator('.prepared-finding-row .smart-repair-item').click();
    assert.deepEqual(await page.locator('#prepared-text')
      .evaluate(e=>[e.selectionStart,e.selectionEnd]),[30,39]);
    assert((await page.locator('#prepared-highlights').textContent()).includes('fries day'));
    await splice(14,19,'burnt sienna');
    await page.getByRole('button',{name:'Accept: Friday',exact:true}).click();
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===3);
    assert.equal(await page.inputValue('#original-text'),mixedOriginal);
    assert.equal(await page.inputValue('#prepared-text'),
      'amber parcel; burnt sienna parcel on Friday');
    assert.deepEqual(candidates.at(-1).regions.map(r=>r.source_layer),
      ['original','starting_prepared','accepted_source']);
    assert.equal(candidates.at(-1).occurrences[0].source_revision,1);
    assert(await rows.nth(2).locator('input[type=checkbox]').first().isChecked());
    assert(!await rows.nth(1).locator('input[type=checkbox]').first().isChecked());
    await details(rows.nth(1));
    await rows.nth(1).getByLabel('Correction intent').selectOption('recognition');
    await page.click('#check-corrections');
    assert.equal(await rows.locator('input[type=checkbox]:checked').count(),3);
    await details(rows.first());
    await rows.first().getByLabel('Correction intent').selectOption('style_only');
    await page.click('#check-corrections');
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    await page.unroute('**/api/cleanup');

    // Anchor choices revalidate and uncheck; a neighboring edit cannot become an anchor.
    await fresh('send the parcel on fries day');
    await splice(5,9,''); await rows.first().waitFor();
    await details(rows.first());
    await rows.first().getByLabel('Correction intent').selectOption('recognition');
    await rows.first().getByLabel('Phrase start').fill('5');
    await rows.first().getByLabel('Phrase end').fill('15');
    assert(await rows.first().locator('input[type=checkbox]').first().isDisabled());
    assert(await page.isDisabled('#save-corrections'),
      'unreviewed anchor cannot save an old mapping');
    await rows.first().getByRole('button',{name:'Review anchor'}).click();
    await page.waitForFunction(()=>
      document.querySelector('.prepared-correction-row .smart-repair-item')
        ?.textContent==='the parcel → parcel');
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.locator('#prepared-highlights .zero-width-change').count());
    // A later edit can exhaust the prior expansion's bounded context; renew review.
    await splice(15,24,'Friday');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
      .textContent.startsWith('partial:'));
    await fresh('send the parcel on fries day');
    await splice(5,9,''); await splice(15,24,'Friday');
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===2);
    await details(rows.first());
    await rows.first().getByLabel('Phrase end').fill('28');
    await rows.first().getByRole('button',{name:'Review anchor'}).click();
    await page.waitForFunction(()=>/partial|ambiguous/.test(
      document.querySelector('#smart-repair-note').textContent));

    // Exact-equal rows group without losing occurrences; style-only remains excluded.
    await fresh('umber parcel; umber parcel'); await splice(0,5,'amber');
    await splice(14,19,'amber');
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===2);
    for(let i=0;i<2;i++){
      await details(rows.nth(i));
      await rows.nth(i).getByLabel('Correction intent').selectOption('recognition');
    }
    assert.equal(await page.locator('.correction-group').count(),1);
    assert((await page.locator('.correction-group').textContent()).includes('2 exact-equal'));
    await page.click('#uncheck-corrections');
    assert.equal(await page.inputValue('#prepared-text'),'amber parcel; amber parcel');

    const many=Array.from({length:21},(_,i)=>`u${String(i).padStart(2,'0')}`).join('; ');
    await fresh(many);
    for(let i=20;i>=0;i--)await splice(i*5,i*5+3,`a${String(i).padStart(2,'0')}`);
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===21);
    for(let i=0;i<21;i++){
      await details(rows.nth(i));
      await rows.nth(i).getByLabel('Correction intent').selectOption('recognition');
    }
    assert(await page.isDisabled('#save-corrections'));
    assert((await page.locator('#prepared-save-state').textContent()).includes('20 grouped'));
    await rows.last().locator('input[type=checkbox]').first().uncheck();
    assert(await page.isEnabled('#save-corrections'));

    // Latest-only candidate work: both an obsolete success and error are discarded.
    for(const code of [200,503]){
      await fresh('umber parcel');
      let release,entered,finished;
      const gate=new Promise(r=>release=r),waiting=new Promise(r=>entered=r);
      const done=new Promise(r=>finished=r);
      let calls=0;
      await page.route('**/personal-corrections/candidates',async route=>{
        if(++calls!==1)return route.continue();
        const response=await route.fetch();entered();await gate;
        if(code===200)await route.fulfill({response});
        else await route.fulfill({status:503,json:{detail:'obsolete'}});
        finished();
      });
      await splice(0,5,'amber');await waiting;
      await splice(0,5,'ochre');await splice(0,5,'azure');
      release();await done;
      await page.waitForFunction(()=>
        document.querySelector('.prepared-correction-row .smart-repair-item')
          ?.textContent==='umber → azure');
      assert.equal(calls,2,'one active and only latest queued request');
      await page.unroute('**/personal-corrections/candidates');
    }

    // Test revision guards independently of AbortController: a transport may ignore abort.
    await page.evaluate(()=>{
      const actual=window.fetch;
      window.fetch=(url,options)=>actual(url,String(url).endsWith('/api/cleanup')
        ? {...options,signal:undefined}:options);
    });
    for(const retry of [false,true])for(const code of [200,503]){
      await fresh('umber parcel');
      let release,entered,finished;
      const gate=new Promise(r=>release=r),waiting=new Promise(r=>entered=r);
      const done=new Promise(r=>finished=r);
      let attempts=0;
      await page.route('**/api/cleanup',async route=>{
        attempts++;
        if(retry&&attempts===1)return route.fulfill({status:503,json:{detail:'Synthetic refusal'}});
        const response=await route.fetch();entered();await gate;
        if(code===200)await route.fulfill({response});
        else await route.fulfill({status:503,json:{detail:{private:'obsolete generation'}}});
        finished();
      });
      await page.locator('#original-text').dispatchEvent('input');
      if(retry){
        await page.waitForFunction(()=>
          document.querySelector('#outgoing-kind').dataset.state==='error');
        await page.click('#retry-cleanup');
      }
      await waiting;
      await splice(0,5,'ochre');release();await done;
      await page.waitForLoadState('networkidle');
      assert.equal(await page.inputValue('#prepared-text'),'ochre parcel');
      assert.equal(await page.inputValue('#original-text'),'umber parcel');
      assert(!(await page.locator('#smart-repair-note').textContent())
        .includes('obsolete generation'));
      await page.unroute('**/api/cleanup');
    }

    // A sent approval never binds to a new passage, even identical Original.
    for(const code of [200,503,409]){
      await fresh('umber parcel');await splice(0,5,'amber');await rows.first().waitFor();
      await details(rows.first());
      await rows.first().getByLabel('Correction intent').selectOption('recognition');
      let release,entered,finished;
      const gate=new Promise(r=>release=r),waiting=new Promise(r=>entered=r);
      const done=new Promise(r=>finished=r);
      await page.route('**/personal-corrections/episodes',async route=>{
        entered();await gate;
        await route.fulfill({status:code,json:{detail:{private:'old save'}}});finished();
      });
      await page.click('#save-corrections');await waiting;
      const sent=writes.at(-1);
      await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
      await page.keyboard.insertText('umber parcel');
      await splice(0,5,'ochre');
      await page.waitForFunction(()=>
        document.querySelector('.prepared-correction-row .smart-repair-item')
          ?.textContent==='umber → ochre');
      release();await done;await page.waitForLoadState('networkidle');
      assert.equal(await page.inputValue('#prepared-text'),'ochre parcel');
      assert.notEqual(candidates.at(-1).binding.passage_id,sent.binding.passage_id);
      assert(await page.locator('#retry-corrections').isHidden());
      assert(!(await page.locator('#prepared-save-state').textContent())
        .startsWith('Saved selected'));
      await page.unroute('**/personal-corrections/episodes');
    }
    // A current conflict requires renewed selection; restart refreshes preconditions.
    await details(rows.first());
    await rows.first().getByLabel('Correction intent').selectOption('recognition');
    await page.route('**/personal-corrections/episodes',route=>route.fulfill({status:409,
      json:{detail:{code:'personal_correction_replacement_conflict',private:'never display'}}}));
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Save refused'));
    await page.waitForFunction(()=>
      !document.querySelector('.prepared-correction-row input').checked);
    assert(await page.isDisabled('#save-corrections'));
    assert(!(await page.locator('#prepared-save-state').textContent()).includes('never display'));
    await page.unroute('**/personal-corrections/episodes');
    const instance=candidates.at(-1).binding.prepared_id;
    assert.equal((await page.request.post(process.argv[1]+'/__fixture/restart')).status(),200);
    await page.click('#nav-corrections');await page.waitForLoadState('networkidle');
    await page.click('#nav-workspace');await page.waitForLoadState('networkidle');
    assert.equal(await page.inputValue('#prepared-text'),'ochre parcel');
    assert.equal(candidates.at(-1).binding.prepared_id,instance);
    assert(await page.isDisabled('#save-corrections'));

    // Repetitive maximum passage: real candidate latency and editable browser path.
    await fresh('word '.repeat(20000));
    const started=Date.now();await splice(99995,99999,'term');
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===1);
    const maxPassageMilliseconds=Date.now()-started;
    assert(maxPassageMilliseconds<4000,`bounded edit/review took ${maxPassageMilliseconds}ms`);
    assert.equal((await page.inputValue('#prepared-text')).length,100000);
    await splice(100000,100000,'!');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
      .textContent.includes('Comparison limit'));
    assert.equal((await page.inputValue('#prepared-text')).length,100001);
    assert(await page.isDisabled('#save-corrections'));
    assert(await page.isEnabled('#copy-outgoing'));
    await page.click('#copy-outgoing');
    assert.equal(await page.evaluate(()=>window.fixtureCopied.length),100001);
    assert.equal(writes.length,8,
      'four real requests and four deliberately refused/late test requests');
    assert.equal(await page.evaluate(()=>sessionStorage.length),0);
    const storage=await page.evaluate(()=>Object.keys(localStorage));
    assert(storage.every(k=>k==='local-text.workspace-preferences.v1'));
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({passed:true,saveRequests:writes.length,candidateRequests:candidates.length,
      maxPassageMilliseconds,
      checks:['whole Original seed','editable Prepared','second repeated occurrence/codepoints',
      'manual designation','selected-only real v3 persistence',
      'exact frozen retry after lost acknowledgement','named replacement and revision',
      'late committed save while typing','warning cancellation',
      'identical whole replacement/new passage','empty/whitespace exact Outgoing',
      'read-only recovery without draft mutation','private candidate failure preserves Prepared',
      'generated/manual/later accepted layers','inline Accept and finding selection',
      'manual designation and style exclusion','following anchor and neighbor exclusion',
      'exact occurrence grouping','20/21 mappings without truncation',
      'latest-only stale success/error isolation','maximum repetitive passage responsiveness',
      'generation/Retry success and error isolation independent of abort',
      'late Save success/error after identical whole replacement',
      'current conflict requires renewed review',
      'known restart preserves wording not authorization',
      'over-limit edit/copy without save','no draft storage','no provider calls']}));
  } finally {await browser.close();}
})().catch(e=>{console.error(e.stack);process.exit(1);});
"""

REVIEW_SETUP = r"""
const {chromium}=require(process.env.PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,
    executablePath:process.env.CHROMIUM_EXECUTABLE});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
    page.setDefaultTimeout(6000);
    const writes=[];
    page.on('request',r=>{
      if(r.method()==='POST'&&r.url().endsWith('/episodes'))writes.push(r.postDataJSON());
    });
    await page.goto(process.argv[1]);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='unchanged');
    const rows=page.locator('.prepared-correction-row');
    async function splice(start,end,text){
      const before=await page.inputValue('#prepared-text');
      const expected=before.slice(0,start)+text+before.slice(end);
      const reviewed=page.waitForResponse(r=>r.url().endsWith('/candidates')
        &&r.request().postDataJSON().current_prepared_text===expected);
      await page.locator('#prepared-text').focus();
      await page.locator('#prepared-text')
        .evaluate((e,[s,t])=>e.setSelectionRange(s,t),[start,end]);
      await page.keyboard.insertText(text);
      await (await reviewed).finished();await page.waitForLoadState('networkidle');
    }
    async function details(row){
      if(!await row.locator('details').evaluate(e=>e.open))await row.locator('summary').click();
    }
    async function recognize(row){
      await details(row);await row.getByLabel('Correction intent').selectOption('recognition');
    }
"""

REVIEW_TEARDOWN = r"""
  } finally {await browser.close();}
})().catch(e=>{console.error(e.stack);process.exit(1);});
"""

ACCEPTED_TOUCH_CHECKS = r"""
    const replacement=__REPLACEMENT__, candidates=[];
    page.on('request',r=>{
      if(r.url().endsWith('/candidates'))candidates.push(r.postDataJSON());
    });
    await page.route('**/api/cleanup',r=>r.fulfill({json:{status:'unchanged',
      prepared_text:'umber parcel on fries day',correction_mode:'smart',provider:'synthetic',
      model:'synthetic',attempts:[],lexical_repairs:[],findings_status:'complete',findings:[{
        original_span:{start:0,end:5,text:'umber'},prepared_span:{start:0,end:5,text:'umber'},
        reason:'Synthetic recognition alternative',alternatives:['amber']}]
    }}));
    await page.fill('#original-text','umber parcel on fries day');
    await page.locator('#original-text').dispatchEvent('input');
    await page.getByRole('button',{name:'Accept: amber',exact:true}).click();
    await page.waitForLoadState('networkidle');
    const accepted=candidates.at(-1);
    assert.equal(accepted.occurrences[0].provenance,'accepted_suggestion');
    assert(await rows.first().locator('input[type=checkbox]').first().isChecked());
    await splice(0,5,replacement);
    const touched=candidates.at(-1);
    assert.equal(touched.current_prepared_text,replacement+' parcel on fries day');
    assert.equal(touched.binding.prepared_revision,accepted.binding.prepared_revision+1,
      'a captured touch replaces the candidate revision even with equal text');
    assert.notEqual(touched.binding.review_id,accepted.binding.review_id);
    assert.equal(touched.occurrences.length,0,'old acceptance must be retired');
    assert.equal(touched.regions[0].source_layer,'starting_prepared');
    await details(rows.first());
    assert.equal(await rows.first().getByLabel('Correction intent').inputValue(),'unresolved',
      'manual descendants require recognition designation');
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    await page.click('#check-corrections');
    assert.equal(await rows.locator('input[type=checkbox]:checked').count(),0);
    assert(await page.isDisabled('#save-corrections'));
    if(replacement==='amber'){
      for(const key of ['Control+z','Control+Shift+z']){
        const revision=candidates.at(-1).binding.prepared_revision;
        const reviewed=page.waitForResponse(r=>r.url().endsWith('/candidates')
          &&r.request().postDataJSON().binding.prepared_revision===revision+1);
        await page.locator('#prepared-text').focus();await page.keyboard.press(key);
        await (await reviewed).finished();await page.waitForLoadState('networkidle');
        assert.equal(await page.inputValue('#prepared-text'),'amber parcel on fries day');
        assert.equal(candidates.at(-1).occurrences.length,0);
        assert.equal(candidates.at(-1).regions[0].source_layer,'starting_prepared');
        assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
      }
    }
    await recognize(rows.first());
    assert(await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.isEnabled('#save-corrections'));
    // An explicit designation survives a genuinely disjoint edit.
    await splice(16,25,'Friday');
    const designated=rows.filter({has:page.getByRole('button',
      {name:'umber → '+replacement,exact:true})});
    await details(designated);
    assert.equal(await designated.getByLabel('Correction intent').inputValue(),'recognition');
    assert(await designated.locator('input[type=checkbox]').first().isChecked());
    assert.equal(writes.length,0,'editing, designation and Check all never save');
    console.log(JSON.stringify({passed:true,replacement,
      check:'captured touch retires acceptance and requires recognition designation'}));
"""

REVIEW_CASES = (
    (
        "automatic policy diagnostics and settings",
        (0, 0),
        r"""
    const original='Send teh synthetic parcel.';
    let diagnostic='not_used';
    await page.route('**/api/cleanup',route=>route.fulfill({json:{status:'prepared',
      prepared_text:'Send the synthetic parcel.',correction_mode:'automatic',
      preparation_contract_version:'preparation-v1',personalization_status:diagnostic,
      provider:'synthetic',model:'synthetic',attempts:[],lexical_repairs:[{
        id:'synthetic-spelling',operation:'replacement',queue_position:1,
        context:'Synthetic spelling repair',inspection_reason:'Review generated wording',
        original_span:{start:5,end:8,text:'teh'},prepared_span:{start:5,end:8,text:'the'}
      }],findings_status:'complete',findings:[]}}));
    await page.fill('#original-text',original);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='prepared');
    await rows.first().waitFor();
    assert.equal(await rows.count(),1);
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.isDisabled('#save-corrections'));
    assert.equal(await page.locator('#draft-preparation-mode,#run-smart-correction').count(),0);
    if(process.argv[2])await page.screenshot({path:process.argv[2]+'/234-prepared.png'});
    for(const state of ['unavailable','omitted_limit']){
      diagnostic=state;
      await page.locator('#original-text').dispatchEvent('input');
      await page.waitForFunction(()=>
        document.querySelector('#outgoing-kind').dataset.state==='prepared');
      const note=page.locator('#cleanup-result-status');
      assert(await note.isVisible());
      assert((await note.textContent()).includes(state==='unavailable'
        ?'Saved corrections unavailable':'more than 50 mappings matched'));
      assert.equal(await page.inputValue('#prepared-text'),'Send the synthetic parcel.');
      assert.equal(writes.length,0);
    }
    if(process.argv[2])await page.screenshot({path:process.argv[2]+'/234-omitted.png'});
    await page.click('#nav-corrections');await page.waitForLoadState('networkidle');
    assert.equal(await page.locator('#default-preparation-mode').count(),0);
    assert((await page.locator('.personal-corrections-settings').textContent())
      .includes('they never command replacement'));
    if(process.argv[2])await page.locator('#corrections-manager')
      .screenshot({path:process.argv[2]+'/234-settings.png'});
    console.log(JSON.stringify({passed:true,
      check:'unchecked automatic repair; omission diagnostics; no mode controls or writes'}));
""",
    ),
    (
        "profile changes retire pending preparation",
        (1, 1),
        r"""
    await page.fill('#original-text','send umber parcel');
    await splice(5,10,'amber');await rows.first().waitFor();await recognize(rows.first());
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    // Ignore transport abort so the request sequence must independently reject the late result.
    await page.evaluate(()=>{
      const actual=window.fetch;
      window.fetch=(url,options)=>actual(url,String(url).endsWith('/api/cleanup')
        ?{...options,signal:undefined}:options);
    });
    for(const outcome of [200,503]){
      let release,entered,finished;
      const gate=new Promise(r=>release=r),waiting=new Promise(r=>entered=r);
      const done=new Promise(r=>finished=r);
      await page.route('**/api/cleanup',async route=>{
        entered();await gate;
        await route.fulfill({status:outcome,json:{status:'prepared',
          prepared_text:'send amber parcel',correction_mode:'automatic',lexical_repairs:[{
            id:'late',operation:'replacement',queue_position:1,
            context:'Synthetic repair',inspection_reason:'Review generated wording',
            original_span:{start:5,end:10,text:'umber'},
            prepared_span:{start:5,end:10,text:'amber'}
          }],findings_status:'complete',findings:[],provider:'synthetic',model:'synthetic'}});
        finished();
      });
      await page.click('#clear-text');await page.fill('#original-text','send umber parcel');
      await waiting;await page.click('#nav-corrections');
      await page.waitForLoadState('domcontentloaded');
      await page.click('#personal-corrections-toggle');
      await page.waitForFunction(()=>
        !document.querySelector('#personal-corrections-toggle').disabled);
      release();await done;await page.waitForLoadState('networkidle');
      await page.click('#nav-workspace');
      assert.equal(await page.inputValue('#prepared-text'),'send umber parcel');
      assert.equal(await rows.count(),0);
      assert(await page.isDisabled('#save-corrections'));
      await page.unroute('**/api/cleanup');
    }
    assert.equal(writes.length,2,'one explicit save and its exact retry only');
    console.log(JSON.stringify({passed:true,
      check:'profile disable/enable retires late success and error without rewriting Prepared'}));
""",
    ),
    (
        "optional sentence review and exact retry",
        (1, 1),
        r"""
    const original='Neighbor stays. Send umber parcel! Last stays.';
    await page.fill('#original-text',original);
    const start=original.indexOf('umber');await splice(start,start+5,'amber');
    await recognize(rows.first());
    await page.locator('#prepared-sentences summary').click();
    await page.click('#load-sentence-previews');
    assert.equal(await page.inputValue('#observed-sentence'),'Send umber parcel!');
    assert.equal(await page.inputValue('#intended-sentence'),'Send amber parcel!');
    const check=rows.first().locator('input[type=checkbox]').first();
    assert(!await check.isChecked(),'loading durable sentence fields renews selection');
    await check.check();
    await page.fill('#observed-sentence','🧭'.repeat(501));
    assert(!await check.isChecked());await check.check();
    assert(await page.isDisabled('#save-corrections'));
    await page.fill('#observed-sentence','🧭'.repeat(500));await check.check();
    assert(await page.isEnabled('#save-corrections'),'sentence limits count code points');
    await page.fill('#observed-sentence','Send umber parcel, as reviewed.');
    await check.check();await page.uncheck('#retain-intended-sentence');
    assert(!await check.isChecked(),'removing either sentence renews selection');
    await check.check();await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    assert.deepEqual(writes[1],writes[0]);
    assert.equal(writes[0].observed_sentence,'Send umber parcel, as reviewed.');
    assert.equal(writes[0].intended_sentence,null);
    const receipt=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+writes[0].approval_id)).json();
    assert.equal(receipt.approval.observed_sentence,writes[0].observed_sentence);
    assert.equal(receipt.approval.intended_sentence,null);
    assert.equal(receipt.approval.original_text,original);
    assert.equal(await page.inputValue('#prepared-text'),original.replace('umber','amber'));
    console.log(JSON.stringify({passed:true,
      check:'optional containing sentences, independent edit/removal, 500/501 and frozen retry'}));
""",
    ),
    (
        "sentence source layers, staleness and overlong previews",
        (0, 0),
        r"""
    async function fresh(text){
      await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
      await page.keyboard.insertText(text);await page.waitForLoadState('networkidle');
    }
    async function loadSentences(){
      if(!await page.locator('#prepared-sentences').evaluate(e=>e.open))
        await page.locator('#prepared-sentences summary').click();
      await page.click('#load-sentence-previews');
    }
    const original='Neighbor.\nSend umber parcel on fries day! Next.';
    const prepared=original.replace('umber','amber');
    await page.route('**/api/cleanup',r=>r.fulfill({json:{status:'prepared',
      prepared_text:prepared,correction_mode:'conservative',provider:'synthetic',
      model:'synthetic',attempts:[],findings:[],findings_status:'complete',lexical_repairs:[{
        operation:'replacement',queue_position:1,
        original_span:{start:15,end:20,text:'umber'},
        prepared_span:{start:15,end:20,text:'amber'},
        context:'Send amber parcel on fries day!',inspection_reason:'Synthetic repair'}]
    }}));
    await fresh(original);
    await page.locator('#original-text').dispatchEvent('input');
    await rows.first().waitFor();await page.waitForLoadState('networkidle');
    await loadSentences();
    assert.equal(await page.inputValue('#observed-sentence'),'Send umber parcel on fries day!');
    assert.equal(await page.inputValue('#intended-sentence'),'Send amber parcel on fries day!');
    await page.unroute('**/api/cleanup');
    await fresh(original);
    const pos=original.indexOf('fries day');
    await page.route('**/api/cleanup',r=>r.fulfill({json:{status:'unchanged',
      prepared_text:original,correction_mode:'smart',provider:'synthetic',model:'synthetic',
      attempts:[],lexical_repairs:[],findings_status:'complete',findings:[{
        original_span:{start:pos,end:pos+9,text:'fries day'},
        prepared_span:{start:pos,end:pos+9,text:'fries day'},
        reason:'Synthetic recognition alternative',alternatives:['Friday']}]
    }}));
    await page.locator('#original-text').dispatchEvent('input');
    await page.getByRole('button',{name:'Accept: Friday',exact:true}).waitFor();
    const umber=original.indexOf('umber');await splice(umber,umber+5,'amber');
    await page.getByRole('button',{name:'Accept: Friday',exact:true}).click();
    await page.waitForLoadState('networkidle');await loadSentences();
    assert.equal(await page.inputValue('#observed-sentence'),'Send amber parcel on fries day!',
      'accepted source includes the earlier manual edit, not frozen Original');
    assert.equal(await page.inputValue('#intended-sentence'),'Send amber parcel on Friday!');
    await page.click('#check-corrections');assert(await page.isEnabled('#save-corrections'));
    const current=await page.inputValue('#prepared-text');
    await splice(current.length,current.length,' More.');
    assert(await page.isDisabled('#save-corrections'));
    assert((await page.locator('#sentence-review-state').textContent())
      .includes('Prepared changed'));
    await page.uncheck('#retain-observed-sentence');await page.uncheck('#retain-intended-sentence');
    await page.click('#check-corrections');assert(await page.isEnabled('#save-corrections'));
    await page.unroute('**/api/cleanup');
    const long='x'.repeat(490)+' umber parcel';await fresh(long);
    await splice(491,496,'amber');await recognize(rows.first());await loadSentences();
    await page.click('#check-corrections');assert(await page.isDisabled('#save-corrections'));
    assert.equal(await page.inputValue('#observed-sentence'),'','no silently truncated preview');
    assert((await page.locator('#sentence-review-state').textContent()).includes('overlong'));
    await page.uncheck('#retain-observed-sentence');await page.click('#check-corrections');
    assert(await page.isDisabled('#save-corrections'),'the other overlong sentence still blocks');
    await page.uncheck('#retain-intended-sentence');await page.click('#check-corrections');
    assert(await page.isEnabled('#save-corrections'));
    assert.equal(await page.inputValue('#prepared-text'),long.replace('umber','amber'));
    assert.equal(writes.length,0);
    console.log(JSON.stringify({passed:true,
      check:'source layers, newline boundaries, stale sentence binding and overlong removal'}));
""",
    ),
    (
        "generated repair requires explicit save selection",
        (0, 0),
        r"""
    await page.route('**/api/cleanup',r=>r.fulfill({json:{status:'prepared',
      prepared_text:'I am ready',correction_mode:'conservative',provider:'synthetic',
      model:'synthetic',attempts:[],findings:[],findings_status:'complete',lexical_repairs:[{
        operation:'replacement',queue_position:1,
        original_span:{start:2,end:4,text:'is'},prepared_span:{start:2,end:4,text:'am'},
        context:'I am ready',inspection_reason:'Synthetic unresolved change'}]
    }}));
    await page.fill('#original-text','I is ready');
    await page.locator('#original-text').dispatchEvent('input');
    await rows.first().waitFor();await page.waitForLoadState('networkidle');
    await details(rows.first());
    assert.equal(await rows.first().getByLabel('Correction intent').inputValue(),'recognition');
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.isDisabled('#save-corrections'));
    await page.click('#check-corrections');
    assert(await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert(await page.isEnabled('#save-corrections'));
    assert.equal(writes.length,0);
    console.log(JSON.stringify({passed:true,
      check:'generated repairs start unchecked and require explicit save selection'}));
""",
    ),
    (
        "untracked changed input retires target",
        (1, 1),
        r"""
    await page.fill('#original-text','umber parcel');await splice(0,5,'amber');
    await recognize(rows.first());await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    const receipt=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+writes[0].approval_id)).json();
    const reviewed=page.waitForResponse(r=>r.url().endsWith('/candidates')
      &&r.request().postDataJSON().current_prepared_text==='ochre parcel');
    await page.locator('#prepared-text').evaluate(e=>{
      e.value='ochre parcel';e.dispatchEvent(new InputEvent('input',{
        bubbles:true,inputType:'insertReplacementText',data:'ochre parcel'}));
    });
    await (await reviewed).finished();await page.waitForLoadState('networkidle');
    await details(rows.first());
    assert.equal(await rows.first().getByLabel('Replacement target').inputValue(),'');
    assert.equal(await rows.first().getByLabel('Correction intent').inputValue(),'unresolved');
    assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
    assert.equal(await page.inputValue('#prepared-text'),'ochre parcel');
    await recognize(rows.first());
    await rows.first().getByLabel('Replacement target')
      .selectOption(receipt.approval.mappings[0].entry_id);
    assert(await rows.first().locator('input[type=checkbox]').first().isDisabled());
    await rows.first().getByLabel('Confirm named replacement').check();
    assert(!await rows.first().locator('input[type=checkbox]').first().isDisabled());
    assert.equal(writes.length,2,'only initial save and its exact retry');
    console.log(JSON.stringify({passed:true,
      check:'untracked changed input loses ancestry; explicit target remains available'}));
""",
    ),
    (
        "accepted wording manually changed",
        (0, 0),
        ACCEPTED_TOUCH_CHECKS.replace("__REPLACEMENT__", "'ochre'"),
    ),
    (
        "accepted wording replaced with equal text",
        (0, 0),
        ACCEPTED_TOUCH_CHECKS.replace("__REPLACEMENT__", "'amber'"),
    ),
    (
        "bulk selection after unknown save",
        (2, 3),
        r"""
    await page.fill('#original-text','umber parcel on fries day');
    await splice(0,5,'amber');await splice(16,25,'Friday');
    await recognize(rows.nth(0));await recognize(rows.nth(1));
    await rows.nth(1).locator('input[type=checkbox]').first().uncheck();
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    assert.equal(writes[0].mappings.length,1);
    await page.click('#uncheck-corrections');await page.click('#check-corrections');
    assert.equal(await rows.locator('input[type=checkbox]:checked').count(),2);
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    assert.equal(writes[1].mappings.length,2);
    assert.notEqual(writes[1].approval_id,writes[0].approval_id);
    assert.equal(await rows.locator('input[type=checkbox]:checked').count(),0);
    const previous=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+writes[0].approval_id)).json();
    assert.equal(previous.approval.mappings.length,1,'old UUID still reconciles read-only');
    console.log(JSON.stringify({passed:true,check:'bulk changes save the newly selected batch'}));
""",
    ),
    (
        "replacement restriction and control reset",
        (2, 2),
        r"""
    await page.fill('#original-text','umber parcel');await splice(0,5,'amber');
    await recognize(rows.first());await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    await splice(0,5,'ochre');await details(rows.first());
    assert.notEqual(await rows.first().getByLabel('Replacement target').inputValue(),'');
    await rows.first().getByLabel('Confirm named replacement').check();
    await rows.first().getByLabel('Applicability restriction').fill('Only shipments.');
    assert(await rows.first().locator('input[type=checkbox]').first().isDisabled());
    assert(!await rows.first().getByLabel('Confirm named replacement').isChecked());
    assert((await rows.first().locator('details > p').last().textContent())
      .includes('Proposed: replacement umber → ochre; restriction Only shipments.'));
    await rows.first().getByLabel('Confirm named replacement').check();
    await rows.first().locator('input[type=checkbox]').first().check();
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    const receipt=await (await page.request.get(process.argv[1]
      +'/api/personal-corrections/episodes/'+writes.at(-1).approval_id)).json();
    assert.equal(receipt.approval.mappings[0].applicability_context,'Only shipments.');
    console.log(JSON.stringify({passed:true,
      check:'current restriction preview and renewed confirmation'}));
""",
    ),
    (
        "review failure preserves owner choices",
        (0, 0),
        r"""
    await page.route('**/api/cleanup',r=>r.fulfill({json:{status:'unchanged',
      prepared_text:'umber parcel on fries day',correction_mode:'smart',provider:'synthetic',
      model:'synthetic',attempts:[],lexical_repairs:[],findings_status:'complete',findings:[{
        original_span:{start:0,end:5,text:'umber'},prepared_span:{start:0,end:5,text:'umber'},
        reason:'Synthetic recognition alternative',alternatives:['amber']}]
    }}));
    await page.click('#nav-settings');await page.uncheck('#warn-discard');
    await page.click('#nav-workspace');
    for(const failure of ['unavailable','limit'])for(const intent of ['recognition','style_only']){
      await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
      await page.keyboard.insertText('umber parcel on fries day');
      await page.locator('#original-text').dispatchEvent('input');
      await page.getByRole('button',{name:'Accept: amber',exact:true}).click();
      await page.waitForLoadState('networkidle');await details(rows.first());
      await rows.first().getByLabel('Correction intent').selectOption(intent);
      await rows.first().getByLabel('Applicability restriction').fill('Only shipments.');
      await page.click('#uncheck-corrections');
      if(failure==='unavailable'){
        await page.route('**/personal-corrections/candidates',r=>r.fulfill({status:503,
          json:{detail:{code:'synthetic_unavailable'}}}));
        await splice(16,25,'Friday');assert.equal(await rows.count(),0);
        await page.unroute('**/personal-corrections/candidates');await splice(16,22,'Monday');
      }else{
        await page.locator('#prepared-text').focus();
        await page.locator('#prepared-text')
          .evaluate(e=>e.setSelectionRange(e.value.length,e.value.length));
        await page.keyboard.insertText('x'.repeat(100000));
        await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
          .textContent.startsWith('Comparison limit'));
        assert.equal(await rows.count(),0);
        await splice(25,100025,'');
      }
      await details(rows.first());
      assert.equal(await rows.first().getByLabel('Applicability restriction').inputValue(),
        'Only shipments.');
      assert.equal(await rows.first().getByLabel('Correction intent').inputValue(),intent);
      assert(!await rows.first().locator('input[type=checkbox]').first().isChecked());
      if(intent==='style_only'){
        assert(await rows.first().locator('input[type=checkbox]').first().isDisabled());
      }
    }
    assert.equal(writes.length,0);
    console.log(JSON.stringify({passed:true,
      check:'outage/limit preserve restrictions, exclusions and intent'}));
""",
    ),
    (
        "shifted approval and CART presentation",
        (1, 1),
        r"""
    const original='Please deliver the umber parcel tomorrow';
    await page.fill('#original-text',original);
    const pos=original.indexOf('umber');
    await splice(pos,pos+5,'amber');await recognize(rows.first());
    await page.click('#save-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.includes('unknown'));
    await page.click('#retry-corrections');
    await page.waitForFunction(()=>document.querySelector('#prepared-save-state')
      .textContent.startsWith('Saved selected'));
    await splice(pos,pos+5,'ochre');await details(rows.first());
    await rows.first().getByLabel('Confirm named replacement').check();
    await rows.first().locator('input[type=checkbox]').first().check();
    const prefix='🧭 Additional context before this passage. ';
    await splice(0,0,prefix);
    const correction=rows.filter({has:page.getByRole('button',
      {name:'umber → ochre',exact:true})});
    assert(await correction.locator('input[type=checkbox]').first().isChecked());
    assert(await correction.getByLabel('Confirm named replacement').isChecked());
    await correction.getByRole('button',{name:'umber → ochre',exact:true}).click();
    assert.deepEqual(await page.locator('#prepared-text').evaluate(e=>
      [e.selectionStart,e.selectionEnd,e.value.slice(e.selectionStart,e.selectionEnd)]),
      [pos+prefix.length,pos+prefix.length+5,'ochre']);
    let release;const barrier=new Promise(r=>release=r);let hold=true;
    await page.route('**/api/personal-corrections/candidates',async r=>{
      if(hold)await barrier;await r.continue();
    });
    async function edit(a,b,text){
      await page.locator('#prepared-text').focus();
      await page.locator('#prepared-text').evaluate((e,[s,t])=>e.setSelectionRange(s,t),[a,b]);
      await page.keyboard.insertText(text);
    }
    await edit(0,0,prefix);
    const wording=correction.getByRole('button',{name:'umber → ochre',exact:true});
    assert(await wording.isDisabled(),'pending candidate location must not activate');
    const selection=await page.locator('#prepared-text').evaluate(e=>
      [e.selectionStart,e.selectionEnd]);
    await wording.evaluate(e=>e.dispatchEvent(new MouseEvent('click',{bubbles:true})));
    assert.deepEqual(await page.locator('#prepared-text').evaluate(e=>
      [e.selectionStart,e.selectionEnd]),selection,'stale handlers must not locate');
    assert.equal(await page.locator('#prepared-highlights mark').count(),0);
    const shifted=pos+2*prefix.length;
    await edit(shifted,shifted+5,'azure');await edit(shifted,shifted+5,'ochre');
    hold=false;release();await page.waitForLoadState('networkidle');
    assert(!await correction.locator('input[type=checkbox]').first().isChecked());
    await details(correction);
    assert(!await correction.getByLabel('Confirm named replacement').isChecked());
    assert(await correction.locator('input[type=checkbox]').first().isDisabled());
    await correction.getByLabel('Confirm named replacement').check();
    await correction.locator('input[type=checkbox]').first().check();
    const prepared=await page.inputValue('#prepared-text');
    assert(await page.locator('#prepared-highlights').isVisible());
    await page.click('[aria-label="Maximize Prepared pane"]');
    assert(!await page.locator('#prepared-highlights').isVisible());
    // Rerender review while maximized: presentation must not revive markings.
    await page.click('#uncheck-corrections');await page.click('#check-corrections');
    assert(!await page.locator('#prepared-highlights').isVisible());
    await page.click('[aria-label="Restore Prepared pane"]');
    assert(await page.locator('#prepared-highlights').isVisible());
    assert.equal(await page.inputValue('#prepared-text'),prepared);
    assert(await correction.locator('input[type=checkbox]').first().isChecked());
    assert(await correction.getByLabel('Confirm named replacement').isChecked());
    assert.equal(writes.length,2,'only initial explicit save and exact retry');
    console.log(JSON.stringify({passed:true,
      check:'shifted approval retires on touch; pending locations and CART markings suppressed'}));
""",
    ),
    (
        "server identity representation choice",
        (0, 0),
        r"""
    for(const original of [
      'send Straße parcel; send STRASSE parcel',
      "send can't parcel; send can’t parcel"
    ]){
      await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
      await page.keyboard.insertText(original);
      await splice(5,original.indexOf(' parcel'),'lane');
      // The first replacement changes the second occurrence's UTF-16 position.
      const current=await page.inputValue('#prepared-text');
      const start=current.lastIndexOf('send ')+5,end=current.lastIndexOf(' parcel');
      await splice(start,end,'lane');
      assert.equal(await rows.count(),2);await recognize(rows.nth(0));await recognize(rows.nth(1));
      assert(await page.isDisabled('#save-corrections'));
      assert((await page.locator('#prepared-save-state').textContent())
        .includes('explicit choice'));
      await rows.last().locator('input[type=checkbox]').first().uncheck();
      assert(await page.isEnabled('#save-corrections'));
    }
    assert.equal(writes.length,0);
    console.log(JSON.stringify({passed:true,
      check:'casefold/apostrophe equivalents require a choice'}));
""",
    ),
)


if __name__ == "__main__":
    run_checks(None, checks=CHECKS, expected_counts=(3, 3))
    for name, counts, checks in REVIEW_CASES:
        print(name, flush=True)
        run_checks(None, checks=REVIEW_SETUP + checks + REVIEW_TEARDOWN, expected_counts=counts)
