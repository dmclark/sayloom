#!/usr/bin/env python3
"""Selected Original browser contracts against the shared real, isolated API fixture.

Run with the PLAYWRIGHT_MODULE and CHROMIUM_EXECUTABLE described in
personal_correction_approval.py. No provider, operating data or activation is used.
"""

from personal_correction_approval import run_checks

CHECKS = r"""
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({headless:true,
    ...(process.env.CHROMIUM_EXECUTABLE ? {executablePath:process.env.CHROMIUM_EXECUTABLE} : {})});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:1000},deviceScaleFactor:2});
    page.setDefaultTimeout(5000);
    const errors = [], requests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      if (request.url().includes('/api/')) requests.push({path:new URL(request.url()).pathname,
        body:request.postData() ? JSON.parse(request.postData()) : null});
    });
    const rows = page.locator('#missed-repair-candidate-list > li');
    const selected = () => rows.locator('input[type=checkbox]:checked').count();
    const save = page.locator('#missed-repair-approval');
    const state = page.locator('#missed-repair-review-state');
    const value = selector => page.locator(selector).inputValue();
    const writes = () => requests.filter(r => r.path.endsWith('/episodes'));
    const waitState = expected => page.waitForFunction(expected =>
      document.querySelector('#missed-repair-review-state').dataset.state === expected, expected);
    const waitReview = () => waitState('ready');
    const dismiss = () => page.click('#dismiss-missed-repair');
    async function source(text) {
      if (await page.locator('#missed-repair-review').isVisible()) await dismiss();
      await page.click('#clear-text');
      await page.fill('#original-text', text);
    }
    async function open(start, end) {
      await page.locator('#original-text').focus();
      await page.locator('#original-text').evaluate((editor, [start,end]) => {
        const cp = Array.from(editor.value);
        editor.setSelectionRange(cp.slice(0,start).join('').length,cp.slice(0,end).join('').length);
      }, [start,end]);
      await page.click('#review-original');
      await waitState('editing');
      assert.equal(await value('#original-intended'), '');
    }
    async function derive(intended) {
      await page.fill('#original-intended', intended);
      await page.click('#derive-original-review');
      await waitReview();
      assert.equal(await selected(), 0);
    }
    await page.goto(process.argv[1]);
    await page.waitForSelector('#original-text');
    // Off/no Prepared/no findings; second occurrence after a supplementary character.
    const original = '🧭 umber. Send umber on fries day. ochre.';
    await source(original);
    await open(14,32);
    assert.equal(await value('#selected-original'), 'umber on fries day');
    assert.equal(writes().length,0);
    await derive('amber on Friday');
    assert.equal(await rows.count(),2);
    assert.deepEqual(await rows.locator('input[type=text]').evaluateAll(es=>es.map(e=>e.value)),
      ['umber','amber','fries day','Friday']);
    const candidateRequest=requests.find(r=>r.path.endsWith('/candidates')).body;
    assert.equal(candidateRequest.selection_start,14);
    assert.equal(candidateRequest.selection_end,32);
    assert.equal(candidateRequest.original_text,original);
    assert.equal(candidateRequest.source_kind,'original_selection');
    assert(!('prepared_id' in candidateRequest));
    await rows.nth(1).locator('input[type=checkbox]').check();
    await page.fill('#missed-repair-context','Calendar wording');
    assert.equal(await selected(),0);
    await rows.nth(1).locator('input[type=checkbox]').check();
    await page.fill('#intended-sentence','amber on Friday');
    assert.equal(await selected(),0);
    await rows.nth(1).locator('input[type=checkbox]').check();
    await save.click();
    await waitState('error'); // Fixture commits, then drops the first acknowledgement.
    const frozen = writes()[0].body;
    assert.equal(frozen.mappings.length,1);
    assert.equal(frozen.mappings[0].source_start,23);
    assert.equal(frozen.mappings[0].source_end,32);
    assert.equal(frozen.mappings[0].reusable_before_text,'fries day');
    assert.equal(frozen.mappings[0].reusable_intended_text,'Friday');
    assert(!('original_text' in frozen));
    assert(await page.isDisabled('#original-intended'));
    await save.click(); await waitState('saved');
    assert.deepEqual(writes()[1].body, frozen);
    assert.equal(await value('#original-text'), original);
    assert.equal(await value('#prepared-text'), '');
    assert((await page.locator('#outgoing-kind').textContent()).includes('Using Original'));
    await dismiss();

    // Exact repeats collapse visibly, not arbitrary normalized representations.
    await source('umber and umber'); await open(0,15); await derive('amber and amber');
    assert.equal(await rows.count(),1);
    assert((await rows.textContent()).includes('2 identical occurrences'));
    await dismiss();
    await source('umber and Umber'); await open(0,15); await derive('amber and Amber');
    assert.equal(await rows.count(),2);
    await rows.nth(0).locator('input[type=checkbox]').check();
    await rows.nth(1).locator('input[type=checkbox]').check();
    assert(await save.isDisabled());
    assert((await state.textContent()).includes('Choose one representation'));
    await rows.nth(0).locator('input[type=checkbox]').uncheck();
    assert(await save.isEnabled());
    await dismiss();

    const before=Array.from({length:21},(_,i)=>`umber${i}`).join(' and ');
    const after=Array.from({length:21},(_,i)=>`amber${i}`).join(' and ');
    await source(before); await open(0,before.length); await derive(after);
    assert.equal(await rows.count(),21);
    for (const checkbox of await rows.locator('input[type=checkbox]').all()) await checkbox.check();
    assert(await save.isDisabled());
    assert((await state.textContent()).includes('21 selected'));
    await rows.nth(20).locator('input[type=checkbox]').uncheck();
    assert(await save.isEnabled());
    assert.equal(await rows.count(),21);
    await dismiss();

    // Additions/removals stay visible, disabled, and never become replacements.
    await source('send umber now'); await open(0,14); await derive('send amber now please');
    assert.equal(await rows.count(),2);
    assert(await rows.nth(1).locator('input[type=checkbox]').isDisabled());
    assert((await rows.nth(1).textContent()).includes('Not saveable until anchored'));
    await dismiss();
    await source('umber'); await open(0,5); await derive('');
    assert.equal(await rows.count(),1);
    assert(await rows.nth(0).locator('input[type=checkbox]').isDisabled());
    assert(await save.isDisabled());
    await dismiss();

    // Code-point limits, not maxlength's UTF-16 units. Source edits cannot rebind.
    await source('𐐀'.repeat(200)); await open(0,200); await derive('𐐁'.repeat(200));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isEnabled());
    await rows.nth(0).locator('input[type=text]').nth(1).fill('𐐁'.repeat(201));
    assert.equal(await selected(),0);
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isDisabled());
    await rows.nth(0).locator('input[type=text]').nth(1).fill('𐐁'.repeat(200));
    await page.fill('#missed-repair-context','🧭'.repeat(501));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isDisabled());
    await page.fill('#missed-repair-context','🧭'.repeat(500));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isEnabled());
    await page.fill('#intended-sentence','𐐁'.repeat(501));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isDisabled());
    await page.fill('#intended-sentence','𐐁'.repeat(500));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isEnabled());
    await rows.nth(0).locator('input[type=text]').nth(0).fill('𐐂'.repeat(200));
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isDisabled());
    assert((await state.textContent()).includes('frozen Selected Original range'));
    await dismiss();

    // Settings alone retain manually supplied Intended and source revision.
    await source('umber'); await open(0,5); await derive('amber');
    await page.selectOption('#draft-preparation-mode','off',{force:true});
    assert.equal(await value('#original-intended'),'amber');
    await rows.nth(0).locator('input[type=checkbox]').check();
    assert(await save.isEnabled());
    // Identical replace-all, Undo/Redo, and Clear are new revisions, not text equality.
    await page.locator('#original-text').focus();
    await page.keyboard.press('Control+a'); await page.keyboard.insertText('umber');
    await waitState('stale'); assert(await save.isDisabled());
    await dismiss(); await open(0,5); await derive('amber');
    await page.locator('#original-text').focus(); await page.keyboard.press('Control+z');
    await waitState('stale');
    await dismiss(); await open(0,5); await derive('amber');
    await page.locator('#original-text').focus(); await page.keyboard.press('Control+Shift+z');
    await waitState('stale');
    await dismiss(); await open(0,5); await derive('amber');
    await page.click('#clear-text'); await waitState('stale'); await dismiss();

    // Dismissal, new Intended, another review, and wrong echoes retire late candidates.
    for (const action of ['dismiss','intended','another','echo']) {
      await source('umber'); await open(0,5);
      let release;
      const blocked=new Promise(resolve=>release=resolve);
      const delivered=page.waitForResponse(r=>
        r.url().endsWith('/api/personal-corrections/candidates'));
      await page.route('**/api/personal-corrections/candidates',async route=>{
        const response=await route.fetch(); await blocked;
        if (action==='echo') {
          const body=await response.json(); body.selection_start=1;
          await route.fulfill({response,json:body});
        } else await route.fulfill({response});
      });
      await page.fill('#original-intended','amber'); await page.click('#derive-original-review');
      await page.waitForFunction(()=>document.querySelector('#missed-repair-review-state')
        .dataset.state==='loading');
      if (action==='dismiss') await dismiss();
      if (action==='intended') await page.fill('#original-intended','ochre');
      if (action==='another') await open(0,5);
      release();
      await (await delivered).finished();
      await page.unrouteAll({behavior:'wait'});
      await page.evaluate(()=>new Promise(resolve=>
        requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      if (action==='echo') await waitState('error');
      else if (action==='dismiss') assert(await page.locator('#missed-repair-review').isHidden());
      else await waitState('editing');
      assert(await save.isDisabled());
    }
    // A sent save can commit after Original changes. Late success has no browser effects.
    await source('ochre'); await open(0,5); await derive('orange');
    await rows.nth(0).locator('input[type=checkbox]').check();
    let committed;
    const committedPromise=new Promise(resolve=>committed=resolve);
    let releaseSave;
    const blockedSave=new Promise(resolve=>releaseSave=resolve);
    const deliveredSave=page.waitForResponse(r=>
      r.url().endsWith('/api/personal-corrections/episodes'));
    await page.route('**/api/personal-corrections/episodes',async route=>{
      const response=await route.fetch(); committed(); await blockedSave;
      await route.fulfill({response});
    });
    await save.click(); await committedPromise;
    await page.fill('#original-text','Current unchanged output after stale save.');
    await waitState('stale');
    assert((await state.textContent()).includes('may already be saved'));
    releaseSave(); await (await deliveredSave).finished();
    await page.unrouteAll({behavior:'wait'});
    await page.evaluate(()=>new Promise(resolve=>
      requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    const sent=writes().at(-1).body;
    const receipt=await page.request.get(
      process.argv[1]+'/api/personal-corrections/episodes/'+sent.approval_id);
    assert.equal(receipt.status(),200);
    assert.equal((await receipt.json()).approval.mappings[0].reusable_intended_text,'orange');
    assert.equal(await value('#original-text'),'Current unchanged output after stale save.');
    assert.equal(await state.getAttribute('data-state'),'stale');
    assert(await save.isDisabled());
    assert.equal(writes().length,3);
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,0);

    // An already available synthetic alternative is adopted, never applied or regenerated.
    await source('umber umber');
    await page.route('**/api/cleanup',route=>route.fulfill({json:{
      prepared_text:'Umber umber.',status:'prepared',provider:'synthetic',model:'synthetic',
      correction_mode:'conservative',lexical_repairs:[],attempts:[],findings_status:'complete',
      findings:[{original_span:{start:6,end:11,text:'umber'},
        prepared_span:{start:6,end:11,text:'umber'},reason:'Synthetic ambiguous wording',
        alternatives:['amber','ochre']}],
    }}));
    await page.selectOption('#draft-preparation-mode','conservative',{force:true});
    await page.waitForFunction(()=>document.querySelectorAll('.inspection-entry').length===1);
    await open(6,11);
    assert.equal(await page.locator('#original-review-alternatives button').count(),2);
    const cleanupBeforeAdoption=requests.filter(r=>r.path==='/api/cleanup').length;
    await page.fill('#original-intended','manual alternative');
    await page.locator('#original-review-alternatives button').nth(0).click();
    assert.equal(await value('#original-intended'),'amber');
    assert.equal(await value('#original-text'),'umber umber');
    assert.equal(await value('#prepared-text'),'Umber umber.');
    await page.click('#derive-original-review'); await waitReview();
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,cleanupBeforeAdoption);
    // Removing the offered finding prevents a stale alternative button from adopting it.
    await page.getByRole('button',{name:'Keep umber',exact:true}).click();
    await page.fill('#original-intended','keep manual');
    await page.locator('#original-review-alternatives button').nth(1).click();
    assert.equal(await value('#original-intended'),'keep manual');
    await page.unrouteAll({behavior:'wait'});
    await dismiss();

    // Keyboard opening captures the selection before focus leaves Original.
    await source('umber');
    await page.locator('#original-text').focus();
    await page.keyboard.press('Control+a'); await page.keyboard.press('Tab');
    assert(await page.locator('#review-original').evaluate(e=>e===document.activeElement));
    await page.keyboard.press('Enter'); await waitState('editing');
    assert.equal(await value('#selected-original'),'umber');
    assert.equal(await value('#original-intended'),'');
    await derive('amber');
    // A known restart retires an unsent Original review, including its manual Intended.
    await page.click('#nav-settings'); await page.waitForLoadState('networkidle');
    await page.click('#nav-workspace');
    const restarted=await page.request.post(new URL('/__fixture/restart',page.url()).href);
    assert.equal(restarted.status(),200);
    await page.click('#nav-settings'); await page.waitForLoadState('networkidle');
    await page.click('#nav-workspace'); await waitState('stale');
    assert(await save.isDisabled());
    assert.equal(await value('#original-intended'),'amber');
    assert.equal(writes().length,3);
    assert.deepEqual(requests.filter(r=>/deliver|copy|capture/.test(r.path)),[]);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({passed:true,browserErrors:errors,saveAttempts:writes().length,
      providerCalls:0,episodes:2,mappingRows:2,checks:['Off/no Prepared/no finding',
        'second occurrence and UTF-16 conversion','independent selected save',
        'exact lost-response retry','duplicate collapse/explicit representation choice',
        '21 visible/20 selected','unsaveable operations','200/201 and 500/501 characters',
        'source-slice validation','settings preservation','identical replace/Undo/Redo/Clear',
        'late/dismissed/superseded/wrong-echo candidates','late committed save receipt',
        'available alternative occurrence revalidation',
        'keyboard selection capture','known changed application identity']}));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error.stack);process.exit(1);});
"""


if __name__ == "__main__":
    run_checks(None, checks=CHECKS, expected_counts=(2, 2))
