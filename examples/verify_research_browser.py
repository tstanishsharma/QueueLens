"""Headless UI plus live-worker check for the research monitor."""
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request,urlopen
import json,os,shutil,socket,subprocess,sys,time
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as folder:
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    env=dict(os.environ,PYTHONPATH=str(root/'src'),QUEUELENS_API_TOKEN='browser-research-test-token')
    process=subprocess.Popen([sys.executable,'-m','queuelens.launch','--port',str(port),'--database',folder+'/db'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+20
        while True:
            try:urlopen(base+'/health');break
            except OSError:
                if time.monotonic()>deadline:raise RuntimeError('Research server failed to start')
                time.sleep(.1)
        headers={'Content-Type':'application/json','Authorization':'Bearer browser-research-test-token'}
        def post(path,body):
            with urlopen(Request(base+path,data=json.dumps(body).encode(),headers=headers)) as r:return json.load(r)
        now=datetime.now(timezone.utc).isoformat()
        post('/v1/predictions',dict(model_version='browser-research',event_id='x',event_time=now,probability=.1))
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('QUEUELENS_BROWSER') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
            page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(base+'/tools')
            page.locator('summary').filter(has_text='API access').click()
            page.locator('#api-access input').fill('browser-research-test-token');page.locator('#api-access button').click()
            page.locator('#research-panel summary').click()
            register=page.locator('#research-register')
            register.locator('[name=protocol_id]').fill('browser-protocol')
            register.locator('[name=review_budget]').fill('1');register.locator('[name=look_seconds]').fill('1')
            for flag in ['arrival_model_enabled','delay_correction_enabled','anytime_enabled','decision_allocation_enabled']:
                assert register.locator(f'[name={flag}]').is_checked()
            register.locator('button').click()
            page.wait_for_function("document.querySelector('#research-feedback').textContent.includes('Protocol registered')")
            admit=page.locator('#research-admit')
            admit.locator('[name=model_version]').fill('browser-research');admit.locator('[name=cohort_id]').fill('first')
            admit.locator('[name=event_ids]').fill('x');admit.locator('button').click()
            page.wait_for_function("document.querySelector('#research-feedback').textContent.includes('Cohort admitted')")
            post('/v1/labels',dict(model_version='browser-research',event_id='x',arrival_time=datetime.now(timezone.utc).isoformat(),label=0))
            page.wait_for_function("document.querySelector('#research-results').textContent.includes('within limit')",timeout=25000)
            text=page.locator('#research-results').inner_text()
            for expected in ['Pending selected labels at this look: 0','Assumption:','Reason:','input watermark','Complete reviewed sample']:
                assert expected in text,(expected,text)
            page.get_by_role('button',name='Verify decision replay').click()
            page.wait_for_function("document.querySelector('#research-feedback').textContent.includes('replay verified')")
            page.set_viewport_size(dict(width=390,height=844))
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            assert not errors,errors
            browser.close()
        print('Research browser, four switches, admission, live worker, certificate fields, replay and mobile layout passed')
    finally:
        process.terminate();process.wait(timeout=15)
