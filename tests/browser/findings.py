#!/usr/bin/env python3
"""Synthetic normal-route findings, direct Accept and editor interaction checks.

Browser HTTP crosses the real cleanup route, service, sequential router and OpenAI
adapter with MockTransport, plus the real provider-free candidate route. No live
provider, credentials, operating data, clipboard or durable corrections are used.
Run with PLAYWRIGHT_MODULE and CHROMIUM_EXECUTABLE as in prepared_editing.py.
"""

import asyncio
import json

import httpx
from personal_correction_approval import run_checks

from local_text.cleanup import (
    CleanupPartitionSchedule,
    CleanupRoute,
    CleanupService,
    OpenAIAdapter,
    SequentialCleanupProvider,
)

ORIGINAL = "📝 send umber then umber parcel pigment"
PREPARED = "📝 Send umber, then umber parcel pigment."

CHECKS = r"""
const {chromium}=require(process.env.PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,
    executablePath:process.env.CHROMIUM_EXECUTABLE});
  try {
    const page=await browser.newPage({viewport:{width:1480,height:1050},deviceScaleFactor:2});
    page.setDefaultTimeout(6000);
    const errors=[],cleanups=[],writes=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{
      if(r.url().endsWith('/api/cleanup'))cleanups.push(r.postDataJSON());
      if(r.method()==='POST'&&r.url().endsWith('/episodes'))writes.push(r.postDataJSON());
    });
    await page.goto(process.argv[1]);
    await page.waitForFunction(()=>
      document.querySelector('#outgoing-kind').dataset.state==='unchanged');
    const original='📝 send umber then umber parcel pigment';
    const prepared='📝 Send umber, then umber parcel pigment.';
    await page.fill('#original-text',original);
    const findings=page.locator('.prepared-finding-row');
    await page.waitForFunction(()=>document.querySelectorAll('.prepared-finding-row').length===3);
    // Findings are inspectable hypotheses, not correction candidates to save.
    assert(await page.locator('#smart-repair-review').isVisible());
    assert(await page.locator('#smart-repair-summary').isHidden());
    assert(await page.locator('.prepared-review-actions').isHidden());
    assert.equal(await page.inputValue('#prepared-text'),prepared);
    assert.deepEqual(await page.locator('#prepared-highlights mark').allTextContents(),
      ['umber','parcel','pigment']);
    assert.equal(await findings.locator('input[type=checkbox]:disabled').count(),3);
    assert.equal(await findings.nth(0).locator('button').count(),3); // wording and two alternatives
    assert.equal(await findings.nth(1).locator('button').count(),2);
    assert.equal(await findings.nth(2).locator('button').count(),1);
    // Correctly bound second occurrence, after both astral and punctuation shifts.
    await findings.first().locator('.smart-repair-item').click();
    assert.deepEqual(await page.locator('#prepared-text')
      .evaluate(e=>[e.selectionStart,e.selectionEnd]),[20,25]);
    const mark=await page.locator('#prepared-highlights mark').last().boundingBox();
    await page.mouse.click(mark.x+mark.width/2,mark.y+mark.height/2);
    assert.equal(await findings.last().getAttribute('data-selected'),'true');
    await page.getByRole('button',{name:'Accept: ochre',exact:true}).click();
    await page.waitForFunction(()=>
      document.querySelectorAll('.prepared-correction-row').length===1);
    assert.equal(await page.inputValue('#prepared-text'),
      '📝 Send umber, then ochre parcel pigment.');
    assert.equal(await page.inputValue('#original-text'),original);
    assert.equal(await findings.count(),2);
    assert(await page.locator('.prepared-correction-row input[type=checkbox]').first().isChecked());
    assert((await page.locator('.prepared-correction-row').textContent())
      .includes('Accepted suggestion'));
    assert(await page.locator('#smart-repair-summary').isVisible());
    assert(await page.locator('.prepared-review-actions').isVisible());
    await page.click('#uncheck-corrections'); await page.click('#check-corrections');
    assert.equal(await findings.locator('input:checked').count(),0);
    assert.equal(cleanups.length,1,'Accept and checking must not generate');
    assert.equal(writes.length,0,'Accept and checking must not save');

    // Supported history changes wording, never restores acceptance authorization.
    await page.locator('#prepared-text').focus(); await page.keyboard.press('Control+z');
    assert.equal(await page.inputValue('#prepared-text'),prepared);
    await page.waitForFunction(()=>!document.querySelector('.prepared-correction-row'));
    await page.keyboard.press('Control+Shift+z');
    await page.waitForFunction(()=>document.querySelector('.prepared-correction-row'));
    assert(!await page.locator('.prepared-correction-row input').first().isChecked());

    // Cancel clearing before mutation, preserving exact text on cancel.
    const before=await page.inputValue('#prepared-text');
    page.once('dialog',d=>d.dismiss());
    await page.click('#clear-text');
    assert.equal(await page.inputValue('#prepared-text'),before);
    await page.click('#nav-settings'); await page.uncheck('#warn-discard');
    await page.click('#nav-workspace');

    // Both desktop layouts keep text and mirror aligned. Native wrapping/scroll
    // offsets must agree, with HTML-like text rendered literally.
    const text='📝 umber umber <b>& text\t'+('wrapped text '.repeat(18)+'\n').repeat(30)+'umber\n';
    await page.locator('#original-text').evaluate(e=>{e.focus();e.select()});
    await page.keyboard.insertText(text);
    await page.locator('#prepared-text').focus();
    await page.locator('#prepared-text').evaluate(e=>e.setSelectionRange(9,14));
    await page.keyboard.insertText('amber');
    await page.waitForFunction(()=>document.querySelector('.prepared-correction-row'));
    assert.equal(await page.locator('#prepared-highlights b').count(),0);
    for(const width of [1280,1480])for(const layout of ['stacked','side-by-side']){
      await page.setViewportSize({width,height:1050});
      await page.click('#layout-'+layout);
      assert(await page.locator('#prepared-text').isEditable());
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.locator('#prepared-text').evaluate(e=>{
        e.scrollTop=e.scrollHeight;e.dispatchEvent(new Event('scroll'));
      });
      await page.waitForFunction(()=>{
        const e=document.querySelector('#prepared-text');
        const m=document.querySelector('#prepared-highlights');
        return e.scrollTop>0&&e.scrollTop===m.scrollTop&&e.clientWidth===m.clientWidth;
      });
    }
    // Untracked fallback and composition remain editable and cannot revive a target.
    await page.fill('#prepared-text','new wording');
    await page.locator('#prepared-text').dispatchEvent('compositionstart');
    await page.locator('#prepared-text').evaluate(e=>{
      e.setSelectionRange(e.value.length,e.value.length);
      e.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertCompositionText',data:'語'}));
      e.value+='語';
      e.dispatchEvent(new InputEvent('input',{inputType:'insertCompositionText',data:'語'}));
    });
    await page.locator('#prepared-text').dispatchEvent('compositionend');
    assert.equal(await page.inputValue('#prepared-text'),'new wording語');
    await page.keyboard.press('Control+z');
    assert.equal(await page.inputValue('#prepared-text'),'new wording');
    assert.equal(cleanups.length,1);
    assert.equal(writes.length,0);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({passed:true,mockedProviderRequests:1,saveRequests:0,checks:[
      'normal HTTP/service/router/adapter findings','second occurrence and shifted Unicode offsets',
      'bidirectional text/list selection','zero/one/multiple alternatives',
      'Accept edits only Prepared',
      'checked acceptance distinct from unresolved findings','Undo/Redo retires authorization',
      'cancel clearing before mutation','1280/1480 stacked/side-by-side mirror alignment',
      'literal HTML-like text','composition and untracked fallback']}));
  }finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exit(1)});
"""


def run():
    calls = []

    def respond(request):
        calls.append(request)
        payload = {
            "prepared_text": PREPARED,
            "findings": [
                {
                    "original_span": {"start": start, "end": end, "text": word},
                    "prepared_span": {"start": start + 1, "end": end + 1, "text": word},
                    "reason": "Synthetic recognition hypothesis; not verified intent.",
                    "alternatives": alternatives,
                }
                for start, end, word, alternatives in [
                    (18, 23, "umber", ["amber", "ochre"]),
                    (24, 30, "parcel", ["package"]),
                    (31, 38, "pigment", []),
                ]
            ],
        }
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": json.dumps(payload)}],
                    }
                ],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    adapter = OpenAIAdapter("synthetic-not-a-credential", client)
    provider = SequentialCleanupProvider(
        (CleanupRoute(adapter, "synthetic-quota"),),
        partition_schedule=CleanupPartitionSchedule(7, (7,)),
    )
    try:
        run_checks(
            None,
            checks=CHECKS,
            expected_counts=(0, 0),
            cleanup_service=CleanupService(provider, adapter.model, 7),
        )
        assert len(calls) == 1
    finally:
        asyncio.run(client.aclose())


if __name__ == "__main__":
    run()
