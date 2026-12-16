#!/usr/bin/env python3
"""Provider-free cleanup feedback and layout checks using the isolated editor fixture."""

import argparse
from pathlib import Path

from personal_correction_approval import run_checks

CHECKS = r"""
const {chromium}=require(process.env.PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,
    executablePath:process.env.CHROMIUM_EXECUTABLE});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
    await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{
      value:{writeText:async text=>{window.fixtureCopied=text;}}
    }));
    const errors=[], requests=[];
    page.setDefaultTimeout(6000);
    page.on('pageerror',e=>errors.push(e.message));
    let outcome='failure', withAttempts=true, serial=0;
    await page.route('**/api/cleanup',async route=>{
      const request=route.request().postDataJSON(); requests.push(request);
      const failed=outcome==='failure';
      await route.fulfill({json:{
        prepared_text:outcome==='generated'?'Send the synthetic parcel.':request.original_text,
        status:failed?'provider_error':outcome==='generated'?'prepared':'unchanged',
        model:'fixture-model', lexical_repairs:[], findings_status:'complete', findings:[],
        attempts:withAttempts?[
          {provider:'fixture',model:'primary',route_index:0,outcome:'failure'},
          {provider:'fixture',model:'backup',route_index:1,outcome:failed?'failure':'success'},
        ]:[],
        error:failed?{code:'fixture_unavailable',message:`Safe fixture failure ${++serial}`,
          retry_action:'Retry cleanup or continue with Original.',http_status:503}:null,
      }});
    });
    await page.goto(process.argv[1]);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='unchanged');
    const review=page.locator('#smart-repair-review');
    const warning=page.locator('#cleanup-status');
    const details=page.locator('#cleanup-attempt-details');
    const retry=page.locator('#retry-cleanup');
    const route=page.locator('#cleanup-disclosure');
    const screenshot=async name=>{
      if(process.argv[2])await page.screenshot({path:`${process.argv[2]}/${name}.png`});
    };
    const geometry=()=>page.evaluate(()=>['#original-text','#prepared-text'].map(s=>{
      const r=document.querySelector(s).getBoundingClientRect();
      return [r.x,r.y,r.width,r.height];
    }));
    assert(await review.isHidden());
    assert.equal(await page.locator('#inspect-prepared-approvals').count(),0);
    assert(await warning.isVisible());
    assert(await route.evaluate(e=>e.parentElement.id==='cleanup-attempt-details'));
    await warning.click();await route.locator('summary').click();
    assert(await page.locator('#cleanup-processing-disclosure').isVisible());
    await warning.click();
    await page.click('#layout-side-by-side');
    await page.locator('#workspace-resizer').focus(); await page.keyboard.press('ArrowRight');
    const split=await page.locator('#workspace-resizer').getAttribute('aria-valuenow');
    const emptyGeometry=await geometry();
    await screenshot('cleanup-empty');
    await page.fill('#original-text','Send the synthetic parcel.');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-review').hidden);
    assert(await review.isHidden()); assert(await retry.isHidden());
    assert.deepEqual(await geometry(),emptyGeometry);
    // Automatic preparation keeps the existing 700 ms debounce.
    await warning.filter({hasText:'Clean up unavailable'}).waitFor();
    assert.equal(await warning.evaluate(e=>getComputedStyle(e).color),'rgb(161, 38, 34)');
    assert.equal(await page.locator('#cleanup-attempt-list li').count(),2);
    await page.waitForFunction(()=>document.querySelector('#smart-repair-review').hidden);
    assert(await retry.isVisible()); assert(await review.isHidden());
    assert.deepEqual(await geometry(),emptyGeometry);
    await warning.focus();
    assert(await warning.evaluate(e=>getComputedStyle(e).outlineStyle!=='none'));
    await page.keyboard.press('Enter');
    assert(await details.evaluate(e=>e.open));
    assert((await page.locator('#cleanup-recovery').textContent())
      .includes('Safe fixture failure 1'));
    assert(!(await page.locator('#cleanup-recovery').textContent()).includes('using Original'));
    const copy=page.locator('#cleanup-recovery button');
    await copy.click();
    const copied=await page.evaluate(()=>window.fixtureCopied);
    assert(copied.includes('Safe fixture failure 1'));
    assert(!copied.includes('Send the synthetic parcel.'));
    const ledger=await page.locator('#cleanup-recovery dl').evaluate(e=>
      [...e.querySelectorAll('dt')].map(term=>
        `${term.textContent}: ${term.nextElementSibling.textContent}`).join('\n'));
    assert.equal(copied,ledger);
    assert(await page.locator('#cleanup-processing-disclosure').isVisible());
    assert.deepEqual(await geometry(),emptyGeometry);
    await warning.focus();
    await page.keyboard.press('Space'); assert(!await details.evaluate(e=>e.open));
    // A failed retry refreshes safe details, including when there are no attempts.
    withAttempts=false; await retry.click();
    await page.waitForFunction(()=>
      document.querySelector('#cleanup-recovery').textContent.includes('failure 2'));
    assert.equal(await page.locator('#cleanup-attempt-list li').count(),0);
    assert.equal(await warning.textContent(),'Clean up unavailable');
    await warning.click(); assert(await page.locator('#cleanup-recovery').isVisible());
    assert.deepEqual(await geometry(),emptyGeometry);
    await warning.click();
    // Retry uses Original and backup success retains normal attempt information.
    outcome='success'; withAttempts=true; await retry.click();
    await page.waitForFunction(()=>document.querySelector('#cleanup-result-status')
      .textContent==='Prepared with backup model');
    assert.equal(requests.length,3);
    assert(requests.every(r=>r.original_text==='Send the synthetic parcel.'));
    assert.equal(await warning.textContent(),'Attempt details');
    assert(await page.locator('#cleanup-recovery').isHidden()); assert(await retry.isHidden());
    await warning.click();
    assert(await page.locator('#cleanup-processing-disclosure').isVisible());
    await warning.click();
    const count=requests.length;
    await page.locator('#original-text').focus(); await page.keyboard.press('Control+Enter');
    assert.equal(requests.length,count);
    // A manual Prepared correction survives a failure-only retry shortcut.
    outcome='failure'; await page.fill('#original-text','Send umber parcel.');
    await warning.filter({hasText:'Clean up unavailable'}).waitFor();
    await page.fill('#prepared-text','Send amber parcel.');
    await page.locator('.prepared-correction-row').waitFor();
    const protectedCount=requests.length;
    await page.locator('#original-text').focus(); await page.keyboard.press('Control+Enter');
    assert.equal(requests.length,protectedCount);
    assert.equal(await page.inputValue('#prepared-text'),'Send amber parcel.');
    assert((await page.locator('#retry-cleanup-state').textContent()).includes('protected'));
    assert(await page.locator('#save-corrections').isVisible());
    assert.deepEqual(await geometry(),emptyGeometry);
    assert.equal(await page.locator('#workspace-resizer').getAttribute('aria-valuenow'),split);
    await warning.click();
    await screenshot('cleanup-failure-populated');
    page.on('dialog',dialog=>dialog.accept());
    await page.click('#clear-text');
    assert(await retry.isHidden()); assert(await page.locator('#cleanup-result').isVisible());
    assert.equal(await warning.textContent(),'Attempt details');
    await warning.click();
    assert(await page.locator('#cleanup-processing-disclosure').isVisible());
    await warning.click();
    await page.locator('#original-text').focus(); await page.keyboard.press('Control+Enter');
    assert.equal(requests.length,protectedCount);
    // A server comparison limit can accompany generated text with zero candidates.
    outcome='generated';
    await page.route('**/personal-corrections/candidates',async route=>{
      const response=await route.fetch(),result=await response.json();
      await route.fulfill({json:{...result,candidates:[],comparison_status:'limit',
        unreviewed_regions:[{region_position:1,reason:'comparison_limit'}]}});
    });
    await page.fill('#original-text','send the synthetic parcel');
    await page.waitForFunction(()=>document.querySelector('#prepared-text')
      .value==='Send the synthetic parcel.');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
      .textContent.startsWith('limit:'));
    assert(await review.isVisible());
    assert(await page.locator('#smart-repair-summary').isHidden());
    assert(await page.locator('.prepared-review-actions').isHidden());
    assert.deepEqual(await geometry(),emptyGeometry);
    await page.unroute('**/personal-corrections/candidates');
    await page.route('**/personal-corrections/candidates',route=>
      route.fulfill({status:503,json:{detail:'Synthetic unavailable'}}));
    await page.locator('#original-text').dispatchEvent('input');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-note')
      .textContent.startsWith('Review unavailable'));
    assert(await review.isVisible());
    await page.unroute('**/personal-corrections/candidates');
    outcome='failure';await page.click('#clear-text');
    await page.waitForFunction(()=>document.querySelector('#smart-repair-review').hidden);
    // Disclosures stay inside the flag area at both desktop widths and layouts.
    for(const width of [1280,1440])for(const scale of [1,1.5])
      for(const layout of ['stacked','side-by-side']){
      await page.setViewportSize({width,height:1000});
      await page.evaluate(scale=>document.documentElement.style.fontSize=`${16*scale}px`,scale);
      await page.click(`#layout-${layout}`);
      const before=await geometry();
      const emptyCount=requests.length;
      await page.locator('#original-text').focus(); await page.keyboard.press('Control+Enter');
      assert.equal(requests.length,emptyCount);
      await page.fill('#original-text','Another synthetic passage.');
      await warning.filter({hasText:'Clean up unavailable'}).waitFor();
      await warning.click();
      await route.evaluate(e=>e.open=true);
      assert.deepEqual(await geometry(),before);
      const flags=page.locator('.prepared-flags');
      assert(await flags.evaluate(e=>e.scrollWidth<=e.clientWidth+1));
      await flags.hover();await page.mouse.wheel(0,600);
      await page.waitForFunction(()=>document.querySelector('.prepared-flags').scrollTop>0);
      await page.locator('#cleanup-recovery button').focus();
      await page.keyboard.press('Tab');
      assert(await route.locator('summary').evaluate(e=>e===document.activeElement));
      await retry.focus();
      assert(await retry.evaluate(e=>{
        const r=e.getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight;
      }));
      await page.click('#clear-text');
      // Clear resets the failure; the next iteration begins empty.
    }
    assert.deepEqual(errors,[]);
    console.log('Cleanup feedback: empty, failure +/- attempts, retries, manual protection, '
      +'keyboard, reset, stable desktop geometry.');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exit(1)});
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots-dir", type=Path)
    arguments = parser.parse_args()
    run_checks(arguments.screenshots_dir, checks=CHECKS, expected_counts=(0, 0))
