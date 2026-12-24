"""Optional Chromium UI verification. Requires Playwright and a browser installation."""
import os,sys,time,subprocess,tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
 env=dict(os.environ,PYTHONPATH=str(root/'src')+os.pathsep+os.environ.get('PYTHONPATH',''),QUEUELENS_DB=folder+'/db')
 subprocess.run([sys.executable,'examples/seed_dashboard.py'],cwd=root,env=env,check=True)
 server=subprocess.Popen([sys.executable,'-m','uvicorn','queuelens.api:app','--host','127.0.0.1','--port','8129'],cwd=root,env=env,stdout=subprocess.DEVNULL)
 try:
  for _ in range(100):
   try:
    urlopen('http://127.0.0.1:8129/health');break
   except OSError:time.sleep(.1)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('QUEUELENS_BROWSER') or __import__('shutil').which('chromium'),headless=True,args=['--no-sandbox'])
   page=browser.new_page()
   errors=[]
   page.on('pageerror',lambda error:errors.append(str(error)))
   page.goto('http://127.0.0.1:8129/tools')
   if os.environ.get('QUEUELENS_API_TOKEN'):
    page.locator('summary').filter(has_text='API access').click()
    page.locator('#api-access input').fill(os.environ['QUEUELENS_API_TOKEN'])
    page.locator('#api-access button').click()
   page.locator('#submit').click()
   page.wait_for_function("document.querySelector('#status').textContent === 'Above threshold'")
   page.locator('input[name=time]').fill('2026-01-01T00:00')
   page.locator('#submit').click()
   page.wait_for_function("document.querySelector('#status').textContent === 'More evidence needed'")
   import json
   from urllib.request import Request
   def setup(route,body):
    headers={'Content-Type':'application/json'}
    if os.environ.get('QUEUELENS_API_TOKEN'):headers['Authorization']='Bearer '+os.environ['QUEUELENS_API_TOKEN']
    with urlopen(Request('http://127.0.0.1:8129'+route,data=json.dumps(body).encode(),headers=headers)) as response:
     assert response.status==200 or response.status==201
   setup('/v1/predictions',dict(model_version='fresh-browser-model',event_id='x',event_time='2026-01-01T00:00:00Z',probability=.1))
   setup('/v1/blocks',dict(model_version='fresh-browser-model',block_id='future-batch',event_ids=['x'],request_time='2026-01-01T00:00:00Z',budget=1))
   page.locator('summary').filter(has_text='Create a monitoring plan').click()
   page.locator('#create-plan input[name=plan_id]').fill('browser-plan')
   page.locator('#create-plan input[name=model_version]').fill('fresh-browser-model')
   future=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat().replace('+00:00','Z')
   page.locator('#create-plan textarea').fill(future+' | future-batch')
   page.locator('#create-plan button').click()
   page.wait_for_function("document.querySelector('#plan-checks').textContent.includes('scheduled')")
   with page.expect_download() as download_info:
    page.locator('#plan-export').click()
   download=download_info.value
   target=Path(folder)/download.suggested_filename
   download.save_as(target)
   import json
   report=json.loads(target.read_text())
   assert report['plan']['plan_id']=='browser-plan'
   assert report['configuration']['version']=='fresh-browser-model'
   page.locator('summary').filter(has_text='Import predictions').click()
   payload=b'model_version,event_id,event_time,probability\nimport-v,a,2026-01-01T00:00:00Z,0.1\nimport-v,b,2026-01-01T00:00:00Z,0.9\n'
   page.locator('#csv-import input').set_input_files(dict(name='predictions.csv',mimeType='text/csv',buffer=payload))
   page.locator('#csv-import button').click()
   page.wait_for_function("document.querySelector('#import-result').textContent.includes('2 predictions added')")
   page.locator('summary').filter(has_text='Create a review batch').click()
   form=page.locator('#create-batch')
   form.locator('[name=model_version]').fill('import-v')
   form.locator('[name=block_id]').fill('import-b')
   form.locator('[name=event_ids]').fill('a,b')
   form.locator('[name=request_time]').fill('2026-01-01T00:01')
   form.locator('[name=budget]').fill('2')
   form.locator('button').click()
   page.wait_for_function("document.querySelector('#batch-feedback').textContent.includes('Saved 2')")
   page.locator('#submit').click()
   page.wait_for_function("document.querySelector('#pending').textContent==='2'")
   page.locator('summary').filter(has_text='Submit a review label').click()
   labels=page.locator('#label-form')
   labels.locator('[name=model_version]').fill('import-v')
   labels.locator('[name=arrival_time]').fill('2026-01-01T00:02')
   for event_id,value in [('a','1'),('b','0')]:
    labels.locator('[name=event_id]').fill(event_id)
    labels.locator('[name=label]').select_option(value)
    labels.locator('button').click()
    page.wait_for_function("document.querySelector('#label-feedback').textContent==='Review label saved.'")
   page.locator('#query [name=time]').fill('2026-01-01T00:02')
   page.locator('#submit').click()
   page.wait_for_function("document.querySelector('#pending').textContent==='0' && document.querySelector('#status').textContent==='Above threshold'")
   page.locator('summary').filter(has_text='Import review labels').click()
   labels_csv=b'model_version,event_id,arrival_time,label\nimport-v,a,2026-01-01T00:02:00Z,1\nimport-v,b,2026-01-01T00:02:00Z,0\n'
   page.locator('#labels-import input').set_input_files(dict(name='labels.csv',mimeType='text/csv',buffer=labels_csv))
   page.locator('#labels-import button').click()
   page.wait_for_function("document.querySelector('#labels-import-result').textContent.includes('2 identical records reused')")
   page.locator('#load-signals').click()
   page.wait_for_function("document.querySelector('#signals').textContent.length>0")
   page.locator('#csv-import input').set_input_files(dict(name='queue.csv',mimeType='text/csv',
    buffer=b'model_version,event_id,event_time,probability\nqueue-v,a,2026-01-01T00:00:00Z,0.1\nqueue-v,b,2026-01-01T00:00:00Z,0.9\n'))
   page.locator('#csv-import button').click()
   page.wait_for_function("document.querySelector('#import-result').textContent.includes('2 predictions added')")
   form=page.locator('#create-batch')
   form.locator('[name=model_version]').fill('queue-v')
   form.locator('[name=block_id]').fill('queue-b')
   form.locator('button').click()
   page.wait_for_function("document.querySelector('#batch-feedback').textContent.includes('Saved 2')")
   page.get_by_text('Review queue',exact=True).click()
   enqueue=page.locator('#queue-enqueue')
   enqueue.locator('[name=model_version]').fill('queue-v')
   enqueue.locator('[name=block_id]').fill('queue-b')
   enqueue.locator('[name=deadline]').fill((datetime.now(timezone.utc)+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'))
   enqueue.locator('button').click()
   page.wait_for_function("document.querySelector('#queue-feedback').textContent.includes('2 queued')")
   page.locator('#queue-claim button').click()
   page.wait_for_function("document.querySelector('#queue-complete').hidden===false")
   page.locator('#queue-complete [name=label]').select_option('1')
   page.locator('#queue-complete button').click()
   page.wait_for_function("document.querySelector('#queue-status').textContent.includes('1 completed')")
   page.locator('#query [name=time]').fill((datetime.now(timezone.utc)+timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M'))
   page.locator('#submit').click()
   page.wait_for_function("document.querySelector('#pending').textContent==='1'")
   page.locator('#load-diagnostics').click()
   page.wait_for_function("document.querySelector('#diagnostics').textContent.includes('Cause remains unidentified')")
   # Editing the query must not leave evidence for the previous population visible.
   page.locator('#query [name=threshold]').fill('31')
   assert page.locator('#result').is_hidden()
   assert page.locator('#diagnostics').text_content()==''
   assert page.locator('#signals').text_content()==''
   assert not errors,errors
   page.set_viewport_size(dict(width=390,height=844))
   assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
   print('Browser passed: completed/pending decisions, plan creation, status refresh, mobile width, report download, no JavaScript exceptions')
   browser.close()
 finally:
  server.terminate();server.wait(timeout=10)
