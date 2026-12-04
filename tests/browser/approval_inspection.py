#!/usr/bin/env python3
"""Provider-free #211 browser contracts against disposable real receipt APIs.

Run with PLAYWRIGHT_MODULE and CHROMIUM_EXECUTABLE (see personal_correction_approval.py).
--serve exposes the same synthetic fixture for agent-browser visual inspection.
Test-only restart/deletion controls are never application routes. Fixtures exercise
recognition substitutions and anchored addition/removal, not owner repair examples.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from alembic import command
from fastapi.testclient import TestClient

from local_text.admin import _alembic_config
from local_text.app import create_app
from local_text.cleanup import PreparationMode
from local_text.config import Profile, Settings
from local_text.personal_corrections import PersonalCorrectionStore
from local_text.prepared_corrections import PreparedApproval
from local_text.prompt_store import PromptStore
from local_text.target_store import TargetStore

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from test_personal_corrections_v2_approval import populated_v2  # noqa: E402
from test_personal_corrections_v2_migration import episode, mapping  # noqa: E402
from test_prepared_corrections import approval  # noqa: E402
from test_prepared_corrections import mapping as v3_mapping  # noqa: E402

CHECKS = r"""
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({headless:true,
    ...(process.env.CHROMIUM_EXECUTABLE ? {executablePath:process.env.CHROMIUM_EXECUTABLE} : {})});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:2});
    const errors=[], requests=[];
    page.on('pageerror', e=>errors.push(e.message));
    page.on('request', r=>{if(r.url().includes('/api/')) requests.push({
      path:new URL(r.url()).pathname, method:r.method(), body:r.postData()});});
    page.setDefaultTimeout(5000);
    await page.goto(process.argv[1]);
    const fixture=await (await page.request.get(process.argv[1]+'/__fixture/state')).json();
    const detail=page.locator('#approval-detail');
    const state=page.locator('#approval-detail-state');
    const rows=page.locator('#approvals-list li');
    const waitDetail=()=>page.waitForFunction(()=>
      document.querySelector('#approval-detail-state').textContent.startsWith('Committed'));
    async function inspect(id) {
      await page.fill('#approval-uuid',id); await page.click('#approval-lookup button');
      await waitDetail();
    }
    const output=()=>page.evaluate(()=>['#original-text','#prepared-text'].map(s=>
      document.querySelector(s).value).concat(document.querySelector('#outgoing-kind').textContent));
    await page.fill('#original-text','new unrelated work');
    await page.waitForLoadState('networkidle');
    const outgoingBefore=requests.filter(r=>r.path==='/api/outgoing-state').length;
    const before=await output();
    await page.click('#nav-settings');
    await page.waitForFunction(()=>document.querySelectorAll('#approvals-list li').length===20);
    assert(!(await page.locator('#approvals-list').textContent()).includes('umber'));
    assert(!requests.some(r=>r.path.startsWith('/api/personal-corrections/episodes/')));
    await page.click('#approvals-older');
    await page.waitForFunction(()=>document.querySelectorAll('#approvals-list li').length===3);
    assert(await page.isDisabled('#approvals-older'));
    await inspect(fixture.v3);
    const original=await detail.locator('h5').filter({hasText:'Retained Original'})
      .evaluate(e=>e.nextElementSibling.textContent);
    assert.equal(original,fixture.original);
    assert.equal(await detail.locator('img,script,iframe').count(),0);
    assert((await detail.textContent()).includes('Saved entry revision'));
    assert((await detail.textContent()).includes('"revision": 8'));
    assert((await detail.textContent()).includes('"enabled": false'));
    await detail.locator('article').nth(1).locator('summary').last().click();
    assert((await detail.locator('article').nth(1).textContent())
      .includes('"intended_term": "ochre"'));
    assert.equal(await detail.locator('h5').filter({hasText:'Reusable intended phrase'}).first()
      .evaluate(e=>e.nextElementSibling.textContent),'amber');
    assert((await detail.textContent()).includes('Mapping 2 · addition'));
    assert((await detail.textContent()).includes('Mapping 3 · removal'));
    await inspect(fixture.v2.approval_id);
    assert((await detail.textContent()).includes('Unavailable in this historical receipt.'));
    assert(!(await detail.textContent()).includes('Retained Original (exact whitespace)umber'));
    await inspect(fixture.legacy);
    assert((await detail.textContent()).includes('personal-correction-receipt-v1'));
    assert((await detail.textContent()).includes('Unavailable in this historical receipt.'));
    assert.deepEqual(await output(),before);
    assert.equal(requests.filter(r=>r.path==='/api/outgoing-state').length,outgoingBefore);

    // Restart reconciliation of a committed pending v2 is read-only, never v3 conversion.
    await page.request.post(process.argv[1]+'/__fixture/restart');
    const v2=await page.request.post(process.argv[1]+'/api/personal-corrections/episodes',
      {data:fixture.v2});
    assert.equal(v2.status(),200);
    const altered=structuredClone(fixture.v2); altered.applicability_context='changed';
    assert.equal((await page.request.post(process.argv[1]+'/api/personal-corrections/episodes',
      {data:altered})).status(),409);
    altered.approval_id='00000000-0000-0000-0000-000000000099';
    assert.equal((await page.request.post(process.argv[1]+'/api/personal-corrections/episodes',
      {data:altered})).status(),409);

    // Commit via the real v3 API, drop only the acknowledgement, then reconcile by UUID.
    const frozen=fixture.pending;
    frozen.application_instance_id=(await (await page.request.get(
      process.argv[1]+'/api/personal-corrections')).json()).application_instance_id;
    await page.route('**/api/personal-corrections/episodes',async route=>{
      const response=await route.fetch(); assert.equal(response.status(),201);
      await route.abort('failed');
    });
    await page.evaluate(async payload=>{
      try { await fetch('/api/personal-corrections/episodes',{method:'POST',
        headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}); }
      catch {}
    },frozen);
    await page.unroute('**/api/personal-corrections/episodes');
    await inspect(frozen.approval_id);
    await page.request.post(process.argv[1]+'/__fixture/restart');
    const retry=await page.request.post(process.argv[1]+'/api/personal-corrections/episodes',
      {data:frozen});
    assert.equal(retry.status(),200);
    const changed=structuredClone(frozen); changed.original_text+=' ';
    assert.equal((await page.request.post(process.argv[1]+'/api/personal-corrections/episodes',
      {data:changed})).status(),409);
    await page.reload();
    assert.equal(await page.inputValue('#original-text'),'');
    assert.equal(await page.inputValue('#approval-uuid'),'');
    await page.click('#nav-settings'); await inspect(frozen.approval_id);

    // Selected detail must not arrive after a newer selection, close, page or workspace.
    for(const action of ['selection','close','pagination','workspace','input']) {
      let release; const gate=new Promise(resolve=>{release=resolve});
      let entered; const waiting=new Promise(resolve=>{entered=resolve});
      let completed; const finished=new Promise(resolve=>{completed=resolve});
      await page.route('**/episodes/'+fixture.v3,async route=>{
        const response=await route.fetch(); entered(); await gate;
        await route.fulfill({response}); completed();
      });
      await page.fill('#approval-uuid',fixture.v3); await page.click('#approval-lookup button');
      await waiting;
      if(action==='selection') await inspect(fixture.legacy);
      if(action==='close') await page.click('#approval-close');
      if(action==='pagination') await page.click('#approvals-latest');
      if(action==='workspace') {
        await page.click('#nav-workspace'); await page.fill('#original-text','newer work');
      }
      if(action==='input') await page.fill('#approval-uuid',fixture.legacy);
      release(); await finished; await page.unroute('**/episodes/'+fixture.v3);
      await page.waitForLoadState('networkidle');
      assert(!(await detail.textContent()).includes(fixture.original));
      if(action==='workspace') {
        assert.equal(await page.inputValue('#original-text'),'newer work');
        await page.click('#nav-settings');
      }
    }
    // Late list response cannot replace a newer page or reopen content after leaving.
    let release, entered, completed;
    const gate=new Promise(r=>{release=r}), waiting=new Promise(r=>{entered=r});
    const finished=new Promise(r=>{completed=r});
    await page.route('**/episodes?*',async route=>{
      const response=await route.fetch(); entered(); await gate;
      await route.fulfill({response}); completed();
    });
    await page.click('#approvals-latest'); await waiting;
    await page.click('#nav-workspace'); release(); await finished;
    await page.unroute('**/episodes?*'); await page.waitForLoadState('networkidle');
    assert.equal(await rows.count(),0);
    await page.click('#nav-settings');
    await page.fill('#approval-uuid','00000000-0000-0000-0000-000000000098');
    await page.click('#approval-lookup button');
    await page.waitForFunction(()=>document.querySelector('#approval-detail-state')
      .textContent.includes('does not prove'));
    assert.equal(await detail.textContent(),'');
    await page.request.post(process.argv[1]+'/__fixture/delete');
    await page.fill('#approval-uuid',fixture.v3); await page.click('#approval-lookup button');
    await page.waitForFunction(()=>document.querySelector('#approval-detail-state')
      .textContent.includes('does not prove'));
    await page.route('**/episodes/*',route=>route.fulfill({status:503,
      json:{detail:{private:'must not render this error'}}}));
    await page.click('#approval-lookup button');
    await page.waitForFunction(()=>document.querySelector('#approval-detail-state')
      .textContent.includes('remains unknown'));
    assert(!(await state.textContent()).includes('must not render'));
    await page.unroute('**/episodes/*');
    // Exercise the retained browser's frozen pending-v2 transport without enabling
    // any new v2 backend writes. The selected Prepared editor belongs to #210.
    const profile=await (await page.request.get(
      process.argv[1]+'/api/personal-corrections')).json();
    await page.route('**/personal-corrections/candidates',route=>{
      const {before_text,after_text,original_text,...metadata}=route.request().postDataJSON();
      return route.fulfill({json:{...metadata,
        application_instance_id:profile.application_instance_id,
        expected_authorization_generation:profile.authorization_generation,
        observed_sentence:before_text,intended_sentence:after_text,applicability_context:null,
        candidates:[{operation:'replacement',queue_position:1,context:'',inspection_reason:'',
          identity_key:['umber','amber'], original_span:{start:0,end:5,text:'umber'},
          prepared_span:{start:0,end:5,text:'amber'}}]}});
    });
    const waitReview=s=>page.waitForFunction(s=>
      document.querySelector('#missed-repair-review-state').dataset.state===s,s);
    async function oldReview() {
      await page.click('#nav-workspace'); await page.click('#clear-text');
      await page.fill('#original-text','umber');
      await page.locator('#original-text').evaluate(e=>{e.focus();e.setSelectionRange(0,5)});
      await page.click('#review-original'); await page.fill('#original-intended','amber');
      await page.click('#derive-original-review'); await waitReview('ready');
      await page.check('#missed-repair-candidate-list input[type=checkbox]');
    }
    let frozenBodies=[];
    await page.route('**/personal-corrections/episodes',async route=>{
      const body=route.request().postData(); frozenBodies.push(body);
      if(frozenBodies.length===1) return route.abort('failed');
      const payload=JSON.parse(body);
      return route.fulfill({json:{approval:payload}});
    });
    await oldReview(); await page.click('#missed-repair-approval'); await waitReview('error');
    assert(await page.isDisabled('#original-intended'));
    await page.click('#missed-repair-approval'); await waitReview('saved');
    assert.equal(frozenBodies.length,2); assert.equal(frozenBodies[0],frozenBodies[1]);
    assert.equal(JSON.parse(frozenBodies[0]).correction_contract_version,'personal-correction-v2');
    await page.click('#dismiss-missed-repair');
    await page.unroute('**/personal-corrections/episodes');
    for(const status of [200,503,409]) {
      await oldReview();
      let release,entered,completed;
      const gate=new Promise(r=>{release=r}), waiting=new Promise(r=>{entered=r});
      const done=new Promise(r=>{completed=r});
      await page.route('**/personal-corrections/episodes',async route=>{
        const payload=route.request().postDataJSON(); entered(); await gate;
        await route.fulfill({status,json:status===200 ? {approval:payload}
          : {detail:{code:status===409?'personal_correction_version_conflict'
            :'personal_correction_save_unavailable'}}}); completed();
      });
      await page.click('#missed-repair-approval'); await waiting;
      if(status!==409) {
        await page.click('#clear-text'); await page.fill('#original-text','new passage');
      }
      release(); await done; await page.waitForLoadState('networkidle');
      assert.equal(await page.isVisible('#missed-repair-saved-result'),false);
      if(status===409) {
        await waitReview('stale');
        assert(await page.isDisabled('#missed-repair-approval'));
        await page.click('#inspect-saved-approvals');
        assert.match(await page.inputValue('#approval-uuid'),/^[a-f0-9-]{36}$/);
      } else {
        assert(await page.isDisabled('#missed-repair-approval'));
        assert.equal(await page.inputValue('#original-text'),'new passage');
      }
      await page.click('#nav-workspace');
      if(await page.isVisible('#missed-repair-review')) await page.click('#dismiss-missed-repair');
      await page.unroute('**/personal-corrections/episodes');
    }
    await page.unroute('**/personal-corrections/candidates');
    await page.click('#nav-settings');
    await page.route('**/episodes?*',route=>route.fulfill({json:{episodes:[],next_cursor:null}}));
    await page.click('#approvals-latest');
    await page.waitForFunction(()=>document.querySelector('#approvals-state')
      .textContent.includes('No approvals'));
    assert(await page.isDisabled('#approvals-older'));
    await page.unroute('**/episodes?*');
    await page.route('**/episodes?*',route=>route.fulfill({status:503,json:{private:'hidden'}}));
    await page.click('#approvals-latest');
    await page.waitForFunction(()=>document.querySelector('#approvals-state')
      .textContent.includes('could not be read'));
    assert.equal(await rows.count(),0);
    assert.deepEqual(errors,[]);
    assert(!requests.some(r=>/cleanup|inspect|deliver|publish/.test(r.path)));
    assert(!requests.some(r=>r.method!=='GET'
      && !['/api/personal-corrections/episodes','/api/personal-corrections/candidates',
        '/api/outgoing-state'].includes(r.path)));
    assert.equal(await page.evaluate(()=>sessionStorage.length),0);
    assert(!(await page.evaluate(()=>JSON.stringify(localStorage))).includes('umber'));
    console.log(JSON.stringify({passed:true,checks:[
      'bounded pagination and explicit detail','v1/v2/v3 text-only rendering',
      'exact Original whitespace','historical vs revised/disabled current state',
      'pending v2 exact/altered/absent after restart','lost v3 acknowledgement and exact retry',
      'reload volatile draft loss and read-only reconciliation','late detail/list isolation',
      'missing/deleted UUID ambiguity','privacy-safe unavailable errors','empty/error pages',
      'frozen pending-v2 browser retry and late success/error retirement',
      'code-only version conflict goes to read-only recovery',
      'no processing/provider/delivery requests or recovery storage']}));
  } finally {await browser.close();}
})().catch(e=>{console.error(e.stack);process.exit(1)});
"""


def run(serve=False):
    scratch = ROOT / ".amp/in/orb-backup"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="approval-inspection-", dir=scratch) as temporary:
        database, v2 = populated_v2(Path(temporary) / "synthetic.sqlite3")
        legacy = str(uuid4())
        with sqlite3.connect(database.path) as db:
            episode(
                db,
                id="legacy",
                approval_id=legacy,
                correction_contract_version="personal-correction-v1",
            )
            mapping(db, id="legacy-mapping", episode_id="legacy")
        command.upgrade(_alembic_config(database.url), "head")
        PromptStore(database).seed_default()
        PromptStore(database).set_preparation_default(PreparationMode.OFF)
        TargetStore(database).seed_defaults()
        store = PersonalCorrectionStore(database)
        original = ' \t🧭\n  umber\n<img src=x onerror="alert(1)">\n '
        mappings = [
            v3_mapping(start=6),
            v3_mapping(
                before="send parcel",
                after="send blue parcel",
                start=20,
                operation="addition",
                before_change_span={"start": 5, "end": 5},
                after_change_span={"start": 5, "end": 10},
            ),
            v3_mapping(
                before="send red parcel",
                after="send parcel",
                start=40,
                operation="removal",
                before_change_span={"start": 5, "end": 9},
                after_change_span={"start": 5, "end": 5},
            ),
        ]
        # Non-Original source ranges are explicitly client-declared history, not snapshots.
        for item in mappings[1:]:
            item["occurrences"][0]["source_layer"] = "starting_prepared"
            item["occurrences"][0]["provenance"] = "manual"
            item["occurrences"][0]["source_revision"] = 0
        saved_id = None
        for index in range(21):
            payload = approval(
                store.application_instance_id,
                expected_authorization_generation=7,
                original_text=original,
                mappings=mappings if index == 20 else [v3_mapping(start=6)],
            )
            saved, _ = store.approve_prepared_mappings(PreparedApproval.model_validate(payload))
            saved_id = saved["approval"]["approval_id"]
        with sqlite3.connect(database.path) as db:
            db.execute("UPDATE personal_correction_entries SET enabled=0, revision=8")
            db.execute(
                "UPDATE personal_correction_entries "
                "SET intended_term='ochre', intended_key='ochre' "
                "WHERE intended_term='amber'"
            )
        settings = Settings(Profile.DEVELOPMENT, database_path=database.path)
        client = TestClient(create_app(settings))
        # This pending request represents a frozen approval sent before a restart.
        pending = approval(
            client.get("/api/personal-corrections").json()["application_instance_id"],
            expected_authorization_generation=7,
        )
        state = {
            "v3": saved_id,
            "v2": v2,
            "legacy": legacy,
            "original": original,
            "pending": pending,
        }

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def handle_request(self):
                nonlocal client
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                if self.path == "/__fixture/state":
                    payload, status, headers = json.dumps(state).encode(), 200, {}
                elif self.path == "/__fixture/restart":
                    client.close()
                    client = TestClient(create_app(settings))
                    payload, status, headers = b"{}", 200, {}
                elif self.path == "/__fixture/delete":
                    with sqlite3.connect(database.path) as db:
                        db.execute("PRAGMA foreign_keys=ON")
                        db.execute(
                            "DELETE FROM personal_correction_episodes WHERE approval_id=?",
                            (saved_id,),
                        )
                    payload, status, headers = b"{}", 200, {}
                else:
                    response = client.request(
                        self.command,
                        self.path,
                        content=body,
                        headers={"Content-Type": "application/json"},
                    )
                    payload, status, headers = (
                        response.content,
                        response.status_code,
                        response.headers,
                    )
                self.send_response(status)
                self.send_header("Content-Type", headers.get("content-type", "application/json"))
                self.send_header("Cache-Control", headers.get("cache-control", "no-store"))
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_POST = handle_request

        server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "0"))), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if serve:
                print(
                    f"Synthetic approval inspection fixture on port {server.server_port}",
                    flush=True,
                )
                worker.join()
            else:
                result = subprocess.run(
                    ["node", "-e", CHECKS, f"http://127.0.0.1:{server.server_port}"],
                    cwd=ROOT,
                    env=os.environ,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                assert result.returncode == 0, result.stdout + result.stderr
                with sqlite3.connect(database.path) as db:
                    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
                    assert db.execute(
                        "SELECT COUNT(*) FROM personal_correction_episodes"
                    ).fetchone() == (23,)
                print(result.stdout.strip())
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)
            client.close()
            database.engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true")
    run(parser.parse_args().serve)
