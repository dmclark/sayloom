#!/usr/bin/env python3
"""Affected synthetic browser checks for Correct Prepared and optional batch review.

Serves the real app/API with a disposable migrated database. Only generation is
synthetic; candidate derivation and selected-mapping persistence use real code.
Requires an installed Node Playwright module (PLAYWRIGHT_MODULE may name it) and
Chromium (CHROMIUM_EXECUTABLE may name an installed executable). Installs nothing.
Run with --serve for an agent-browser desktop session against the same isolated fixture.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command
from fastapi.testclient import TestClient

from local_text.admin import _alembic_config
from local_text.app import create_app
from local_text.cleanup import PreparationMode
from local_text.config import Profile, Settings
from local_text.database import ApplicationDatabase
from local_text.prompt_store import PromptStore
from local_text.target_store import TargetStore

ROOT = Path(__file__).resolve().parents[2]

CHECKS = r"""
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({headless:true,
    ...(process.env.CHROMIUM_EXECUTABLE ? {executablePath:process.env.CHROMIUM_EXECUTABLE} : {})});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:1000},deviceScaleFactor:2});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const requests = [];
    page.on('request', req => {
      if (req.url().includes('/api/')) requests.push({path:new URL(req.url()).pathname,
        body:req.postData() ? JSON.parse(req.postData()) : null});
    });
    const original = 'please send the umber parcel on fries day';
    const starting = 'Please send the umber parcel on fries day.';
    const confirmed = 'Please send the amber parcel on Friday.';
    const value = selector => page.locator(selector).inputValue();
    const writes = () => requests.filter(r => r.path.endsWith('/episodes'));
    const candidates = () => requests.filter(r => r.path.endsWith('/candidates'));
    const layoutChecks = [];
    const reviewState = page.locator('#missed-repair-review-state');
    const waitState = state => page.waitForFunction(state =>
      document.querySelector('#missed-repair-review-state').dataset.state === state, state);
    const waitReview = () => page.waitForFunction(() =>
      document.querySelector('#missed-repair-review-state').dataset.state === 'ready');
    // Mode controls are hidden by the inspection-first surface. Configure the
    // synthetic fixture through its retained handler; Prepared actions stay real.
    const setMode = mode => page.selectOption('#draft-preparation-mode',mode,{force:true});
    async function confirm(text, review) {
      await page.click('#correct-prepared');
      assert.equal(await page.isChecked('#review-personal-corrections'), false);
      await page.fill('#intended-prepared', text);
      if (review) await page.check('#review-personal-corrections');
      await page.click('#confirm-prepared');
      assert.equal(await value('#prepared-text'), text);
      if (review) await waitReview();
    }
    async function reset() {
      if (await page.locator('#missed-repair-review').isVisible()) {
        await page.click('#dismiss-missed-repair');
      }
      await page.click('#clear-text');
      await setMode('off');
      await page.fill('#original-text', original);
      await setMode('conservative');
      await page.waitForFunction(text =>
        document.querySelector('#prepared-text').value === text
        && !document.querySelector('#correct-prepared').hidden, starting);
    }
    async function layout(dialog) {
      const bounds = await page.locator(dialog).evaluate(e => {
        const r=e.getBoundingClientRect();
        return {left:r.left,right:r.right,width:innerWidth,overflow:e.scrollWidth>e.clientWidth,
          pageOverflow:document.documentElement.scrollWidth>innerWidth};
      });
      assert(bounds.left >= 0 && bounds.right <= bounds.width);
      assert(!bounds.overflow && !bounds.pageOverflow);
      const scrollTop = await page.locator(dialog).evaluate(e=>e.scrollTop);
      const actions = page.locator(`${dialog} .missed-repair-actions`);
      await actions.scrollIntoViewIfNeeded();
      const reachable = await actions.evaluate(e => {
        const r=e.getBoundingClientRect();
        const d=e.closest('.missed-repair-inline, .prepared-correction-inline')
          .getBoundingClientRect();
        return r.top>=d.top && r.bottom<=d.bottom && r.bottom<=innerHeight;
      });
      assert(reachable, 'dialog actions must be fully reachable by scrolling');
      layoutChecks.push({dialog,width:bounds.width,actionsReachable:reachable});
      await page.locator(dialog).evaluate((e,top)=>{e.scrollTop=top;},scrollTop);
    }
    async function captureAvailability(name) {
      if (process.argv[2]) {
        fs.mkdirSync(process.argv[2], {recursive:true});
        await page.locator('.prepared-panel .panel-footer')
          .screenshot({path:path.join(process.argv[2],name)});
      }
    }
    await page.goto(process.argv[1]);
    await page.waitForFunction(() =>
      document.querySelector('#mode-save-state').textContent.includes('saved default'));
    assert.equal(await page.locator('#open-missed-repair').count(),0);

    // Original alone must not expose Correct Prepared.
    assert(await page.locator('#correct-prepared').isHidden());
    await page.fill('#original-text', original);
    assert(await page.locator('#correct-prepared').isHidden());
    assert(await page.isDisabled('#correct-prepared'));
    await page.dispatchEvent('#correct-prepared', 'click');
    assert(await page.locator('#prepared-correction-form').isHidden());
    await captureAvailability('correct-prepared-unavailable-desktop.png');

    // A delayed cleanup keeps entry hidden; its successful result makes it available.
    let releaseCleanup;
    const cleanupGate = new Promise(resolve => { releaseCleanup = resolve; });
    await page.route('**/api/cleanup', async route => {
      await cleanupGate;
      await route.continue();
    });
    await setMode('conservative');
    await page.waitForFunction(() =>
      document.querySelector('#outgoing-kind').dataset.state === 'cleaning');
    assert(await page.locator('#correct-prepared').isHidden());
    await page.dispatchEvent('#correct-prepared', 'click');
    assert(await page.locator('#prepared-correction-form').isHidden());
    releaseCleanup();
    await page.waitForFunction(text =>
      document.querySelector('#prepared-text').value === text
      && !document.querySelector('#correct-prepared').hidden, starting);
    await page.unroute('**/api/cleanup');
    assert(await page.locator('#correct-prepared').isEnabled());
    await captureAvailability('correct-prepared-available-desktop.png');
    await page.click('#correct-prepared');
    assert.equal(await value('#intended-prepared'),starting);
    assert.equal(await page.isChecked('#review-personal-corrections'),false);
    assert.equal(await page.locator('dialog[open]').count(),0);
    assert.equal(await page.locator('#prepared-correction-form')
      .evaluate(e=>Boolean(e.closest('.prepared-panel'))),true);
    await layout('#prepared-correction-form');
    await page.fill('#intended-prepared',confirmed);
    await page.check('#review-personal-corrections');
    await page.click('#confirm-prepared');
    await waitReview();
    assert.equal(await value('#original-text'),original);
    assert.equal(await value('#prepared-text'),confirmed);
    const candidateBody = candidates().at(-1).body;
    assert.equal(candidateBody.before_text,starting);
    assert.equal(candidateBody.after_text,confirmed);
    assert.equal(candidateBody.source_kind,'manual_prepared');
    assert.equal(candidateBody.correction_contract_version,'personal-correction-v2');
    assert(!('selection_start' in candidateBody));
    const selections = page.locator('.missed-repair-candidate > input');
    assert.equal(await selections.count(),2);
    assert.deepEqual(await selections.evaluateAll(es => es.map(e=>e.checked)),[false,false]);
    assert((await page.locator('#missed-repair-candidates').innerText())
      .includes('200 characters each'));
    assert((await page.locator('#observed-sentence-count').innerText()).includes('characters'));
    assert((await page.locator('#missed-repair-context').getAttribute('placeholder'))
      .includes('500 characters'));
    assert(!(await page.locator('#missed-repair-form').innerText()).includes('code points'));
    assert(await page.isDisabled('#missed-repair-approval'));
    assert.equal(await page.locator('dialog[open]').count(),0);
    assert(await page.locator('#prepared-text').isVisible());
    assert.equal(await page.locator('#missed-repair-review')
      .evaluate(e=>Boolean(e.closest('.prepared-panel'))),true);
    assert(await page.locator('.prepared-body').evaluate(e=>e.scrollHeight<=e.clientHeight+1),
      'inline review must expand the pane rather than clip its contents');
    await layout('#missed-repair-review');
    await page.locator('.missed-repair-mapping-field input').first().press('Enter');
    assert.equal(writes().length,0,'Enter must not submit or navigate the inline review');
    assert(await page.locator('#missed-repair-review').isVisible());
    await selections.nth(1).check();
    await layout('#missed-repair-review');
    await page.click('#missed-repair-approval');
    await waitState('error');
    assert.equal(await value('#prepared-text'),confirmed);
    assert(await selections.nth(1).isDisabled());
    // Submitted approval keeps its immutable receipt across known instance/generation changes.
    assert.equal((await page.request.post(
      new URL('/__fixture/restart',page.url()).href)).status(),200);
    await page.click('#nav-settings');
    await page.waitForFunction(() =>
      !document.querySelector('#personal-corrections-toggle').disabled);
    await page.click('#personal-corrections-toggle');
    await page.waitForFunction(() => document.querySelector('#personal-corrections-state')
      .textContent.includes('Disabled globally'));
    await page.click('#nav-workspace');
    assert.equal(await reviewState.getAttribute('data-state'),'error');
    await page.route('**/api/personal-corrections/episodes', route => route.fulfill({
      status:422,json:{detail:{code:'invalid_personal_correction_request',
        message:'Validation rejected.',retry_action:'Review values.'}}}));
    await page.click('#missed-repair-approval');
    await waitState('error');
    assert((await reviewState.innerText()).includes('Save outcome is unknown'));
    assert(await selections.nth(1).isDisabled(), 'uncertain attempts must never unlock on retry');
    await page.unroute('**/api/personal-corrections/episodes');
    await page.click('#missed-repair-approval');
    await waitState('saved');
    assert.deepEqual(writes()[0].body,writes()[1].body);
    assert.deepEqual(writes()[1].body,writes()[2].body);
    assert.deepEqual(writes()[1].body.mappings,
      [{operation:'replacement',reusable_before_text:'fries day',reusable_intended_text:'Friday',
        before_change_span:{start:0,end:9},after_change_span:{start:0,end:6}}]);
    assert.equal(writes()[1].body.prepared_id,candidateBody.prepared_id);
    assert.equal(writes()[1].body.confirmation_id,candidateBody.confirmation_id);
    assert(!('before_text' in writes()[1].body));
    assert(!('after_text' in writes()[1].body));
    assert.equal(await page.locator('#missed-repair-saved-mappings').innerText(),
      'fries day → Friday');
    assert.equal(await value('#prepared-text'),confirmed);
    await page.setViewportSize({width:1280,height:1000});

    // Invalid edits stay fixable; a rejected approval never reuses its UUID for changed text.
    await reset(); await confirm(confirmed,true);
    const mappingFields = page.locator('.missed-repair-mapping-field input');
    const beforeValidation = writes().length;
    await mappingFields.nth(1).fill('umber');
    await selections.nth(0).check();
    assert(await page.isDisabled('#missed-repair-approval'), 'unchanged pair cannot be saved');
    assert.equal(writes().length,beforeValidation);
    await mappingFields.nth(0).fill('umber parcel fries');
    await mappingFields.nth(1).fill('amber parcel Friday');
    await page.click('#retain-intended-sentence');
    await selections.nth(0).check();
    await page.click('#missed-repair-approval');
    await waitState('error');
    const rejectedPayload = writes().at(-1).body;
    assert((await reviewState.innerText()).includes('Nothing was saved'));
    assert(await mappingFields.nth(0).isEnabled());
    assert(await page.locator('#missed-repair-context').isEnabled());
    assert(await page.locator('#intended-sentence').isDisabled(), 'removed sentence stays removed');
    assert.deepEqual(await selections.evaluateAll(es=>es.map(e=>e.checked)),[false,false]);
    await mappingFields.nth(0).fill('umber');
    await mappingFields.nth(1).fill('amber');
    await mappingFields.nth(2).fill('UMBER');
    await mappingFields.nth(3).fill('AMBER');
    await selections.nth(0).check(); await selections.nth(1).check();
    await page.click('#missed-repair-approval');
    await waitState('error');
    const duplicatePayload = writes().at(-1).body;
    assert.notEqual(duplicatePayload.approval_id,rejectedPayload.approval_id);
    assert((await reviewState.innerText()).includes('selected pairs must be distinct'));
    assert.deepEqual(await selections.evaluateAll(es=>es.map(e=>e.checked)),[false,false]);
    await selections.nth(0).check();
    await page.click('#missed-repair-approval');
    await waitState('saved');
    assert.notEqual(writes().at(-1).body.approval_id,rejectedPayload.approval_id);
    assert.notEqual(writes().at(-1).body.approval_id,duplicatePayload.approval_id);
    assert.equal(writes().at(-1).body.review_id,rejectedPayload.review_id);
    assert.equal(writes().at(-1).body.intended_sentence,null);
    assert.equal(await value('#prepared-text'),confirmed);

    // An unsent review is retired after a known correction-profile generation change.
    await reset(); await confirm(confirmed,true);
    await selections.nth(0).check();
    const beforeManagement = writes().length;
    const cleanupBeforeManagement = requests.filter(r=>r.path==='/api/cleanup').length;
    await page.click('#nav-settings');
    await page.waitForFunction(() => document.querySelector('#personal-corrections-toggle')
      .textContent.includes('Enable'));
    await page.click('#personal-corrections-toggle');
    await page.waitForFunction(() => document.querySelector('#personal-corrections-state')
      .textContent.includes('Enabled for this local profile'));
    await page.click('#nav-workspace');
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert(await page.isDisabled('#missed-repair-approval'));
    await page.dispatchEvent('#missed-repair-approval','click');
    assert.equal(writes().length,beforeManagement);
    assert.equal(await value('#original-text'),original);
    assert.equal(await value('#prepared-text'),confirmed);
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,cleanupBeforeManagement);

    // A real rejection arriving after management must retire, not revive, an unsent review.
    await reset(); await confirm(confirmed,true);
    await mappingFields.nth(0).fill('umber parcel fries');
    await mappingFields.nth(1).fill('amber parcel Friday');
    let releaseRejection, rejectionFetched;
    const rejectionGate=new Promise(r=>{releaseRejection=r;});
    const rejected=new Promise(r=>{rejectionFetched=r;});
    await page.route('**/api/personal-corrections/episodes',async route=>{
      const response=await route.fetch(); assert.equal(response.status(),422);
      rejectionFetched(); await rejectionGate; await route.fulfill({response});
    });
    await selections.nth(0).check(); await page.click('#missed-repair-approval');
    await rejected;
    await page.click('#nav-settings');
    await page.waitForFunction(()=>document.querySelector('#personal-corrections-toggle')
      .textContent.includes('Disable'));
    await page.click('#personal-corrections-toggle');
    await page.waitForFunction(()=>document.querySelector('#personal-corrections-state')
      .textContent.includes('Disabled globally'));
    await page.click('#nav-workspace');
    releaseRejection();
    await page.waitForFunction(()=>document.querySelector('#missed-repair-review-state')
      .dataset.state !== 'saving');
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert((await reviewState.innerText()).includes('Open a new review'));
    assert(await page.isDisabled('#missed-repair-approval'));
    assert.equal(await page.locator('#missed-repair-approval').innerText(),'Save selected');
    const afterRejectedManagement=writes().length;
    await page.dispatchEvent('#missed-repair-approval','click');
    assert.equal(writes().length,afterRejectedManagement);
    assert.equal(await value('#prepared-text'),confirmed);
    await page.unroute('**/api/personal-corrections/episodes');

    // A profile GET can reveal restart after candidates arrived, with unchanged generation.
    await reset(); await confirm(confirmed,true);
    await selections.nth(0).check();
    assert.equal((await page.request.post(
      new URL('/__fixture/restart',page.url()).href)).status(),200);
    const beforeKnownRestart=writes().length;
    const cleanupBeforeRestart=requests.filter(r=>r.path==='/api/cleanup').length;
    await page.click('#nav-settings'); await page.waitForLoadState('networkidle');
    await page.click('#nav-workspace');
    await waitState('stale');
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert(await page.isDisabled('#missed-repair-approval'));
    await page.dispatchEvent('#missed-repair-approval','click');
    assert.equal(writes().length,beforeKnownRestart);
    assert.equal(await value('#original-text'),original);
    assert.equal(await value('#prepared-text'),confirmed);
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,cleanupBeforeRestart);

    // Settings changes during manual editing stay protected, even when switched Off.
    await reset();
    const generationCount = requests.filter(r=>r.path==='/api/cleanup').length;
    await page.click('#correct-prepared');
    await page.evaluate(() => {
      const e=document.querySelector('#draft-preparation-mode'); e.value='off';
      e.dispatchEvent(new Event('change',{bubbles:true}));
    });
    await page.keyboard.press('Escape');
    assert(await page.locator('#correct-prepared').isVisible());
    await confirm(confirmed,true);
    await page.locator('.missed-repair-mapping-field input').nth(1).fill('Amber');
    await selections.nth(0).check(); await selections.nth(1).check();
    await page.click('#missed-repair-approval');
    await waitState('saved');
    assert.equal(writes().at(-1).body.mappings.length,2);
    assert.equal(writes().at(-1).body.mappings[0].reusable_intended_text,'Amber');
    assert.equal(await value('#prepared-text'),confirmed);
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,generationCount);

    // Every edit revokes selection, including shared sentence/restriction changes.
    await reset(); await confirm(confirmed,true);
    await selections.nth(0).check(); await selections.nth(1).check();
    await page.locator('.missed-repair-mapping-field input').nth(1).fill('Amber');
    assert.deepEqual(await selections.evaluateAll(es=>es.map(e=>e.checked)),[false,true]);
    await page.fill('#missed-repair-context','Only parcel colors');
    assert.deepEqual(await selections.evaluateAll(es=>es.map(e=>e.checked)),[false,false]);
    await selections.nth(1).check();
    await page.fill('#observed-sentence','A reviewed sentence.');
    assert(!await selections.nth(1).isChecked());
    await selections.nth(1).check();
    await page.click('#retain-intended-sentence');
    assert(!await selections.nth(1).isChecked());
    await page.click('#dismiss-missed-repair');

    // None selected/dismissal and unchecked review save nothing, exact text preserved.
    await reset(); await confirm(confirmed,true);
    const writeCount = writes().length;
    await page.click('#dismiss-missed-repair');
    assert.equal(writes().length,writeCount);
    assert.equal(await value('#prepared-text'),confirmed);
    const candidateCount = candidates().length;
    const exact = '  Please send the amber parcel on frriday.\n\nThanks!  ';
    await confirm(exact,false);
    assert.equal(candidates().length,candidateCount);
    assert.equal(writes().length,writeCount);
    await page.waitForFunction(async text => {
      const state = await (await fetch('/api/outgoing-state')).json();
      return state.outgoing_kind === 'prepared' && state.outgoing_text === text;
    }, exact, {polling:100});
    await page.click('#correct-prepared');
    assert.equal(await value('#intended-prepared'),exact);
    await page.fill('#intended-prepared','   ');
    assert(await page.isDisabled('#confirm-prepared'));
    await page.keyboard.press('Escape');
    assert.equal(await value('#prepared-text'),exact);

    // Additions/removals remain visibly unsaveable; confirmed wording stays usable.
    await reset(); await confirm('Please send the umber parcel on fries day now.',true);
    assert.equal(await selections.count(),1);
    assert(await selections.nth(0).isDisabled());
    assert(await page.isDisabled('#missed-repair-approval'));
    assert((await reviewState.innerText()).includes('Additions and removals'));
    await page.click('#dismiss-missed-repair');
    assert.equal(await value('#prepared-text'),'Please send the umber parcel on fries day now.');

    // Stale review, including identical Original input as a non-invalidation control.
    await reset(); await confirm(confirmed,true);
    await page.evaluate(() => document.querySelector('#original-text')
      .dispatchEvent(new Event('input',{bubbles:true})));
    assert.equal(await reviewState.getAttribute('data-state'),'ready');
    await page.evaluate(() => {
      const e=document.querySelector('#original-text'); e.value+=' Changed.';
      e.dispatchEvent(new Event('input',{bubbles:true}));
    });
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert(await page.isDisabled('#missed-repair-approval'));
    assert(await page.locator('#correct-prepared').isHidden());
    assert.equal(writes().length,writeCount);

    // Failure fallbacks may contain Original text, but they are not current Prepared.
    await page.click('#dismiss-missed-repair');
    for (const status of ['timeout','provider_error','unchanged']) {
      await page.route('**/api/cleanup', route => route.fulfill({json:{
        prepared_text:original,status,lexical_repairs:[],attempts:[]}}));
      await page.fill('#original-text',original+' '+status);
      await setMode('conservative');
      await page.waitForFunction(expected =>
        document.querySelector('#outgoing-kind').dataset.state === expected,
        status === 'provider_error' ? 'error' : status);
      assert.equal(await page.locator('#correct-prepared').isVisible(),status === 'unchanged');
      await page.unroute('**/api/cleanup');
    }
    await setMode('off');
    assert(await page.locator('#correct-prepared').isHidden());
    await page.click('#clear-text');
    assert(await page.locator('#correct-prepared').isHidden());

    // Astral characters exercise UTF-16/code-point conversion before and inside a span.
    const unicodeOriginal = '🧭 '+ '𐐀'.repeat(200)+' parcel';
    const unicodeConfirmed = '🧭 '+ '𐐁'.repeat(200)+' parcel.';
    await page.fill('#original-text',unicodeOriginal);
    await setMode('conservative');
    await page.waitForFunction(text=>document.querySelector('#prepared-text').value===text,
      unicodeOriginal+'.');
    await confirm(unicodeConfirmed,true);
    assert.equal(await selections.count(),1);
    const unicodeFields = page.locator('.missed-repair-mapping-field input');
    assert.equal(await unicodeFields.nth(0).inputValue(),'𐐀'.repeat(200));
    assert.equal(await unicodeFields.nth(1).getAttribute('maxlength'),null);
    await selections.nth(0).check();
    assert(await page.isEnabled('#missed-repair-approval'));
    await unicodeFields.nth(1).fill('𐐁'.repeat(201));
    assert.equal(Array.from(await unicodeFields.nth(1).inputValue()).length,201);
    assert(!await selections.nth(0).isChecked());
    await selections.nth(0).check();
    assert(await page.isDisabled('#missed-repair-approval'));
    await unicodeFields.nth(1).fill('𐐁'.repeat(200));
    await page.fill('#missed-repair-context','𐐂'.repeat(500));
    await selections.nth(0).check();
    assert(await page.isEnabled('#missed-repair-approval'));
    await page.fill('#missed-repair-context','𐐂'.repeat(501));
    await selections.nth(0).check();
    assert(await page.isDisabled('#missed-repair-approval'));
    await page.fill('#missed-repair-context','');
    await page.fill('#observed-sentence','𐐀'.repeat(501));
    await selections.nth(0).check();
    assert(await page.isDisabled('#missed-repair-approval'));
    assert.equal(await reviewState.getAttribute('data-state'),'error');
    await page.click('#retain-observed-sentence');
    await selections.nth(0).check();
    assert(await page.isEnabled('#missed-repair-approval'));
    await page.click('#dismiss-missed-repair');

    // A dismissed request cannot reopen review when its real candidate response arrives.
    await reset();
    let releaseCandidates, candidateFetched;
    const candidateGate = new Promise(r=>{releaseCandidates=r;});
    const fetched = new Promise(r=>{candidateFetched=r;});
    await page.route('**/api/personal-corrections/candidates',async route=>{
      const response=await route.fetch(); candidateFetched(); await candidateGate;
      await route.fulfill({response});
    });
    await page.click('#correct-prepared');
    await page.fill('#intended-prepared',confirmed);
    await page.check('#review-personal-corrections');
    await page.click('#confirm-prepared'); await fetched;
    await page.click('#dismiss-missed-repair');
    releaseCandidates(); await page.waitForLoadState('networkidle');
    assert(await page.locator('#missed-repair-review').isHidden());
    assert.equal(await value('#prepared-text'),confirmed);
    await page.unroute('**/api/personal-corrections/candidates');

    // Committed late success cannot revive a review or replace the newly edited Original.
    await reset(); await confirm(confirmed,true);
    let releaseSave, saveCommitted;
    const saveGate=new Promise(r=>{releaseSave=r;});
    const committed=new Promise(r=>{saveCommitted=r;});
    await page.route('**/api/personal-corrections/episodes',async route=>{
      const response=await route.fetch(); assert.equal(response.status(),201);
      saveCommitted(); await saveGate; await route.fulfill({response});
    });
    await selections.nth(0).check(); await page.click('#missed-repair-approval');
    await committed;
    const latePayload=writes().at(-1).body;
    await page.evaluate(()=>{
      const original=document.querySelector('#original-text'); original.value='A new passage.';
      original.dispatchEvent(new Event('input',{bubbles:true}));
    });
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    const preparedBeforeLate=await value('#prepared-text');
    releaseSave(); await page.waitForLoadState('networkidle');
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert.equal(await value('#original-text'),'A new passage.');
    assert.equal(await value('#prepared-text'),preparedBeforeLate);
    const receipt=await page.request.get(
      process.argv[1]+'/api/personal-corrections/episodes/'+latePayload.approval_id);
    assert.equal(receipt.status(),200);
    assert.equal((await receipt.json()).approval.review_id,latePayload.review_id);
    await page.unroute('**/api/personal-corrections/episodes');
    await page.click('#dismiss-missed-repair');

    // Inline editing leaves Original reachable, but an edit revokes confirmation.
    await reset();
    await page.click('#correct-prepared');
    await page.fill('#intended-prepared','Keep my unconfirmed wording.');
    await page.click('#correct-prepared');
    assert.equal(await value('#intended-prepared'),'Keep my unconfirmed wording.');
    const beforeInlineEdit=requests.filter(r=>r.path==='/api/cleanup').length;
    await page.fill('#original-text','A changed Original.');
    assert(await page.locator('#prepared-correction-form').isVisible());
    assert(await page.isDisabled('#confirm-prepared'));
    assert.equal(await value('#intended-prepared'),'Keep my unconfirmed wording.');
    assert.equal(requests.filter(r=>r.path==='/api/cleanup').length,beforeInlineEdit);
    await page.click('#cancel-prepared-correction');
    assert(await page.locator('#prepared-correction-form').isHidden());
    assert.equal(await page.locator('dialog[open]').count(),0);
    await reset(); await confirm(confirmed,true);
    await page.fill('#original-text','Changed while reviewing.');
    assert.equal(await reviewState.getAttribute('data-state'),'stale');
    assert(await page.isDisabled('#missed-repair-approval'));
    await page.locator('#missed-repair-context').focus();
    await page.keyboard.press('Escape');
    assert(await page.locator('#missed-repair-review').isHidden());
    assert.deepEqual(errors,[]);
    const unauthorized = requests.filter(r=>r.path.includes('deliver')
      || r.path.includes('copy') || r.path.includes('capture'));
    assert.deepEqual(unauthorized,[]);
    console.log(JSON.stringify({passed:true,browserErrors:errors,layoutChecks,
      saveAttempts:writes().length,
      checks:['Prepared formatting seed','frozen-start derivation','exact Outgoing',
        'optional unchecked review',
        'two unchecked proposals','save some/all/none','editable mappings','response-loss retry',
        'Off during protected editing without generation','unsupported addition retained',
        'stale Original protection','hidden for empty/Off/busy/stale/failed Prepared',
        'visible for generated/unchanged/user-confirmed Prepared',
        'whitespace rejection','Escape cancellation','desktop fit',
        'Unicode 200/201 phrase and 500/501 restriction/sentence boundaries',
        'candidate and shared edits unselect','dismissed late candidates ignored',
        'unchanged edit blocked; multi-change/equivalent-pair rejection recovers with fresh UUID',
        'profile changes retire unsent review but preserve uncertain exact retry',
        'management during rejection retires recovered review',
        'known restart retires unsent review but preserves submitted receipt',
        'committed stale save reconciles without output changes',
        'no delivery or research calls']}));
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.stack);process.exit(1);});
"""


def run_checks(
    screenshots_dir: Path | None,
    *,
    serve: bool = False,
    checks: str = CHECKS,
    expected_counts: tuple[int, int] = (4, 5),
) -> None:
    scratch = ROOT / ".amp/in/orb-backup"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="local-text-correction-check-", dir=scratch) as temporary:
        database = ApplicationDatabase(Path(temporary) / "synthetic.sqlite3")
        command.upgrade(_alembic_config(database.url), "head")
        prompts = PromptStore(database)
        prompts.seed_default()
        prompts.set_preparation_default(PreparationMode.OFF)
        TargetStore(database).seed_defaults()
        settings = Settings(Profile.DEVELOPMENT, database_path=database.path)
        client = TestClient(create_app(settings))
        lose_first_save_response = True

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, _format: str, *_args: object) -> None:
                pass

            def handle_request(self) -> None:
                nonlocal client, lose_first_save_response
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                if self.command == "POST" and self.path == "/__fixture/restart":
                    client.close()
                    client = TestClient(create_app(settings))
                    payload, status, content_type = b"{}", 200, "application/json"
                elif self.path == "/api/cleanup":
                    request = json.loads(body)
                    original = request["original_text"]
                    result = {
                        "prepared_text": original[0].upper() + original[1:] + ".",
                        "status": "prepared",
                        "provider": "synthetic",
                        "model": "synthetic",
                        "correction_mode": request["correction_mode"],
                        "lexical_repairs": [],
                        "attempts": [],
                    }
                    payload, status, content_type = (
                        json.dumps(result).encode(),
                        200,
                        "application/json",
                    )
                else:
                    response = client.request(
                        self.command,
                        self.path,
                        content=body,
                        headers={"Content-Type": "application/json"} if body else {},
                    )
                    payload, status = response.content, response.status_code
                    content_type = response.headers.get("content-type", "application/json")
                    if (
                        self.path == "/api/personal-corrections/episodes"
                        and lose_first_save_response
                    ):
                        assert status == 201
                        lose_first_save_response = False
                        payload = json.dumps({"detail": "Synthetic lost acknowledgement"}).encode()
                        status = 503
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_POST = do_DELETE = do_PUT = handle_request

        server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "0"))), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if serve:
                print(f"Synthetic Prepared fixture ready on port {server.server_port}", flush=True)
                worker.join()
                return
            result = subprocess.run(
                [
                    "node",
                    "-e",
                    checks,
                    f"http://127.0.0.1:{server.server_port}",
                    str(screenshots_dir.resolve()) if screenshots_dir else "",
                ],
                cwd=ROOT,
                env=os.environ,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            with sqlite3.connect(database.path) as connection:
                assert connection.execute(
                    "SELECT COUNT(*) FROM personal_correction_episodes"
                ).fetchone() == (expected_counts[0],)
                assert connection.execute(
                    "SELECT COUNT(*) FROM personal_correction_episode_mappings"
                ).fetchone() == (expected_counts[1],)
                assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
            print(result.stdout.strip())
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)
            client.close()
            database.engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots-dir", type=Path)
    parser.add_argument("--serve", action="store_true")
    arguments = parser.parse_args()
    run_checks(arguments.screenshots_dir, serve=arguments.serve)


if __name__ == "__main__":
    main()
