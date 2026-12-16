#!/usr/bin/env python3
"""Provider-free navigation and overflow contracts on disposable synthetic state."""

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
    const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:2});
    const errors=[], writes=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{
      if(r.method()!=='GET' && !/\/(outgoing-state|candidates|cleanup)$/.test(r.url()))
        writes.push(r.url());
    });
    let populated=false;
    await page.route('**/api/personal-corrections',async route=>{
      const response=await route.fetch(), profile=await response.json();
      if(populated)profile.entries=Array.from({length:10},(_,i)=>({
        id:`synthetic-${i}`,intended_term:`Synthetic parcel ${i+1}`,enabled:true,revision:1,
        applicability_context:'Synthetic delivery context',
        aliases:[{observed_alias:`synthetic packet ${i+1}`,ambiguous:false}],
      }));
      await route.fulfill({json:profile});
    });
    await page.route('**/api/targets',async route=>{
      const response=await route.fetch(), result=await response.json();
      result.targets=Array.from({length:40},(_,i)=>({...result.targets[0],
        id:`synthetic-target-${i}`,display_name:`Synthetic target ${i+1}`}));
      await route.fulfill({json:result});
    });
    await page.route('**/episodes?*',route=>route.fulfill({json:{
      episodes:populated?Array.from({length:20},(_,i)=>({
        approval_id:`00000000-0000-0000-0000-${String(i+1).padStart(12,'0')}`,
        created_at:'2026-12-10T12:00:00Z',correction_contract_version:'prepared-correction-v3',
        mapping_count:1,snapshot_available:true,
      })):[],next_cursor:null,
    }}));
    await page.goto(process.argv[1]);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='unchanged');
    await page.fill('#original-text','Send the synthetic packet.');
    await page.fill('#prepared-text','Send the synthetic parcel.');
    await page.locator('.prepared-correction-row').waitFor();
    await page.waitForLoadState('networkidle');
    const draft=()=>page.evaluate(()=>['#original-text','#prepared-text'].map(s=>
      document.querySelector(s).value).concat(document.querySelector('#outgoing-kind').textContent));
    const before=await draft();
    await page.click('#nav-corrections');
    await page.locator('#personal-corrections-empty').waitFor();
    assert(await page.locator('#settings-manager').isHidden());
    await page.waitForFunction(()=>document.querySelector('#approvals-state')
      .textContent.includes('No approvals'));
    assert.equal(await page.locator('.utility-rail-item[aria-current]').count(),1);
    assert(await page.locator('#nav-corrections').getAttribute('aria-current')!==null);
    populated=true;
    await page.click('#nav-workspace');
    await page.click('#nav-corrections');
    await page.locator('.personal-correction-card').last().waitFor();
    await page.waitForFunction(()=>document.querySelectorAll('#approvals-list li').length===20);
    const capture=async name=>{
      if(process.argv[2])await page.screenshot({path:`${process.argv[2]}/${name}.png`});
    };
    await capture('saved-corrections');
    // Check wheel and keyboard access, not only overflow CSS or programmatic scroll.
    for(const width of [1280,1440])for(const scale of [1,1.5])
      for(const destination of ['settings','corrections']){
      await page.setViewportSize({width,height:800});
      await page.evaluate(scale=>document.documentElement.style.fontSize=`${16*scale}px`,scale);
      await page.click(`#nav-${destination}`);await page.waitForLoadState('networkidle');
      if(destination==='settings')await page.waitForFunction(()=>
        document.querySelectorAll('.target-row').length===40);
      else await page.waitForFunction(()=>
        document.querySelectorAll('.personal-correction-card').length===10);
      const sheet=page.locator(`#${destination}-manager .settings-sheet`);
      const bounds=await sheet.evaluate(e=>{
        e.scrollTop=0;const r=e.getBoundingClientRect();
        return {bottom:r.bottom,height:e.clientHeight,content:e.scrollHeight,
          horizontal:e.scrollWidth>e.clientWidth+1};
      });
      assert(bounds.content>bounds.height,
        `${destination} must overflow: ${JSON.stringify(bounds)}`);
      assert(bounds.bottom<=801,`${destination} must fit viewport`);
      assert(!bounds.horizontal,`${destination} must not overflow horizontally`);
      await sheet.hover();await page.mouse.wheel(0,600);
      await page.waitForFunction(s=>document.querySelector(s).scrollTop>0,
        `#${destination}-manager .settings-sheet`);
      await page.locator(destination==='settings'
        ?'#warn-discard':'#personal-corrections-toggle').focus();
      await sheet.evaluate(e=>e.scrollTop=0);
      await page.keyboard.press('PageDown');
      await page.waitForFunction(s=>document.querySelector(s).scrollTop>0,
        `#${destination}-manager .settings-sheet`);
      const last=destination==='settings'?'#new-target':'#approval-uuid';
      await page.locator(last).focus();
      await page.keyboard.press('Shift+Tab');
      assert(await sheet.evaluate(e=>e.scrollTop>0));
      assert(await page.locator('.utility-rail')
        .evaluate(e=>e.getBoundingClientRect().bottom<=801));
    }
    await page.evaluate(()=>document.documentElement.style.fontSize='');
    await page.setViewportSize({width:1440,height:900});
    await page.click('#nav-settings');
    await page.locator('#settings-manager .settings-sheet').evaluate(e=>e.scrollTop=0);
    assert(await page.locator('#personal-correction-list').isHidden());
    await page.click('#nav-workspace');
    assert.deepEqual(await draft(),before);
    assert(await page.locator('.prepared-correction-row').isVisible());
    assert.equal(await page.locator('#inspect-prepared-approvals').count(),0);
    await page.click('#nav-corrections');
    assert(await page.locator('#corrections-manager').isVisible());
    await page.locator('#approval-inspection-title').scrollIntoViewIfNeeded();
    assert(await page.locator('#approval-inspection-title').evaluate(e=>{
      const r=e.getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight;
    }));
    await page.click('#toggle-sidebar');
    assert.equal(await page.locator('#nav-corrections').getAttribute('aria-current'),'');
    await page.getByRole('button',{name:'Workspace',exact:true}).click();
    assert.deepEqual(await draft(),before);
    assert.deepEqual(writes,[]);
    assert.deepEqual(errors,[]);
    console.log('Settings split: empty/populated corrections, approval access, draft preserved, '
      +'collapsed navigation, Settings separation, wheel/keyboard overflow at 1280/1440; '
      +'no saved-data writes/providers.');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots-dir", type=Path)
    run_checks(parser.parse_args().screenshots_dir, checks=CHECKS, expected_counts=(0, 0))
