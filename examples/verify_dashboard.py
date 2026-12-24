"""React dashboard interaction, responsive, state and axe checks.

Requires npm ci --prefix frontend, npm run build --prefix frontend, Python
Playwright and a Chromium executable. Screenshots/reports go to audit/frontend-review.
Uses a disposable database and local server, never the user's stored protocols.
"""
from datetime import datetime,timezone,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import csv,io,json,os,shutil,socket,subprocess,sys,time
from playwright.sync_api import sync_playwright,expect
from queuelens.engine import ResearchEngine
from queuelens import PredictionEvent,LabelEvent

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'audit'/'frontend-review';OUT.mkdir(parents=True,exist_ok=True)
AXE=ROOT/'frontend/node_modules/axe-core/axe.min.js'

def main():
 (OUT/'verification.json').unlink(missing_ok=True)
 if not AXE.exists():raise RuntimeError('Run npm ci --prefix frontend before the dashboard checks')
 with TemporaryDirectory() as folder:
  clock=[datetime.now(timezone.utc)-timedelta(minutes=5)]
  db=folder+'/db'
  with ResearchEngine(db,clock=lambda:clock[0]) as e:
   e.register('ui-live-protocol',dict(review_budget=10,look_seconds=1,decision_allocation_enabled=False))
   for i in range(10):e.record_prediction(PredictionEvent('live-model',str(i),clock[0],.1,{}))
   e.admit('ui-live-protocol','Live validation cohort','live-model',[str(i) for i in range(10)])
   clock[0]+=timedelta(seconds=1)
   for i in range(10):e.record_label(LabelEvent('live-model',str(i),clock[0],int(i<2)))
   issued=e.issue('ui-live-protocol','Live validation cohort',1)
   watermark=e._db.execute('SELECT MAX(seq) FROM ql_ledger').fetchone()[0]
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  base=f'http://127.0.0.1:{port}'
  env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),QUEUELENS_DB=db,QUEUELENS_API_TOKEN='dashboard-test-token')
  process=subprocess.Popen([sys.executable,'-m','uvicorn','queuelens.api:app','--host','127.0.0.1','--port',str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  report={'breakpoints':{},'accessibility':{},'checks':[]}
  try:
   deadline=time.monotonic()+15
   while True:
    try:urlopen(base+'/health');break
    except OSError:
     if time.monotonic()>deadline:raise RuntimeError('Dashboard API failed to start')
     time.sleep(.1)
   with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('QUEUELENS_BROWSER') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1050});errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(base,wait_until='networkidle')
    expect(page.get_by_role('heading',name='Monitoring overview',exact=True)).to_be_visible()
    page.evaluate('document.fonts.ready')
    for theme in ['dark','light']:
     if theme=='light':page.get_by_role('button',name='Switch to light theme',exact=True).click()
     page.wait_for_function(f"document.documentElement.classList.contains('dark') === {str(theme=='dark').lower()}")
     for width in [375,768,1024,1440]:
      page.set_viewport_size({'width':width,'height':900 if width==375 else 1050})
      page.screenshot(path=str(OUT/f'{theme}-{width}.png'),full_page=True,animations='disabled')
      dimensions=page.evaluate('({scroll:document.documentElement.scrollWidth,viewport:innerWidth})')
      assert dimensions['scroll']<=width,dimensions
      report['breakpoints'][f'{theme}-{width}']=dimensions
     page.add_script_tag(path=str(AXE))
     results=page.evaluate("async()=>{await new Promise(r=>setTimeout(r,200));return await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})}")
     report['accessibility'][theme]=[{'id':v['id'],'impact':v['impact'],'targets':[n['target'] for n in v['nodes']]} for v in results['violations']]
    # Theme persists across reload.
    page.reload(wait_until='networkidle');assert not page.locator('html').evaluate("el=>el.classList.contains('dark')")
    page.get_by_role('button',name='Switch to dark theme',exact=True).click()
    report['checks'].append('Dark/light themes, persistence, 4 widths, no horizontal page overflow')
    # Sidebar, mobile drawer, and real navigation.
    page.get_by_role('button',name='Collapse sidebar',exact=True).click();assert page.locator('aside').bounding_box()['width']==72
    page.get_by_role('button',name='Expand sidebar',exact=True).click();assert page.locator('aside').bounding_box()['width']==240
    page.set_viewport_size({'width':375,'height':900});page.get_by_role('button',name='Open navigation',exact=True).click()
    expect(page.get_by_role('dialog',name='Workspace navigation')).to_be_visible()
    for _ in range(14):
     page.keyboard.press('Tab')
     assert page.get_by_role('dialog',name='Workspace navigation').evaluate('(el)=>el.contains(document.activeElement)')
    page.get_by_role('navigation',name='Main navigation').get_by_role('button',name='Activity',exact=True).click()
    expect(page.get_by_role('heading',name='Workspace activity',exact=True)).to_be_visible();expect(page.get_by_role('dialog',name='Workspace navigation')).not_to_be_visible()
    page.get_by_role('button',name='Open navigation',exact=True).click();page.keyboard.press('Escape')
    expect(page.get_by_role('dialog',name='Workspace navigation')).not_to_be_visible()
    page.set_viewport_size({'width':1440,'height':1050});page.get_by_role('navigation',name='Main navigation').get_by_role('button',name='Overview',exact=True).click()
    page.get_by_role('navigation',name='Main navigation').get_by_role('button',name='Review queue',exact=True).click()
    expect(page.get_by_role('heading',name='Review queue',exact=True,level=1)).to_be_visible()
    expect(page.get_by_role('link',name='Manage reviews',exact=False)).to_have_attribute('href','/tools')
    page.get_by_role('navigation',name='Main navigation').get_by_role('button',name='Overview',exact=True).click()
    report['checks'].append('240/72px sidebar, mobile focus-trapped drawer, Escape and navigation')
    # Sort, paginate, search, export.
    page.get_by_role('button',name='Sort by Cohort',exact=True).click();page.get_by_role('button',name='Sort by Cohort',exact=True).click()
    assert page.locator('th[aria-sort="ascending"]').inner_text().startswith('Cohort')
    first=page.locator('table tbody tr').first.inner_text();page.get_by_role('button',name='Next page',exact=True).click()
    assert page.locator('table tbody tr').first.inner_text()!=first
    page.get_by_role('button',name='Previous page',exact=True).click()
    page.keyboard.press('Control+k');expect(page.get_by_role('textbox',name='Search cohorts',exact=True)).to_be_focused()
    page.get_by_role('textbox',name='Search cohorts',exact=True).fill('Card payments')
    assert all('Card payments' in s for s in page.locator('table tbody tr td:first-child').all_text_contents())
    with page.expect_download() as download_info:page.get_by_role('button',name='Export CSV',exact=True).click()
    target=OUT/'export-demo.csv';download_info.value.save_as(target)
    records=list(csv.DictReader(io.StringIO(target.read_text(encoding='utf-8-sig'))))
    assert len(records)==15 and all(r['data_source']=='demo' and 'Card payments' in r['cohort'] for r in records)
    page.get_by_role('textbox',name='Filter cohort table',exact=True).fill('does-not-exist')
    expect(page.get_by_role('heading',name='No matching cohorts',exact=True)).to_be_visible()
    page.get_by_role('button',name='Clear filters',exact=True).click()
    page.get_by_role('textbox',name='Filter cohort table',exact=True).fill('Card payments · 648')
    page.get_by_role('button',name='Inspect Card payments · 648',exact=True).click()
    expect(page.get_by_role('dialog')).to_be_visible();expect(page.get_by_text('Demo record · illustrative',exact=True)).to_be_visible()
    page.keyboard.press('Escape')
    page.get_by_role('textbox',name='Filter cohort table',exact=True).fill('')
    report['checks'].append('Keyboard search, table sorting/pagination/filtering, scoped CSV export, cohort details')
    # Notifications and profile controls.
    page.get_by_role('button',name='Notifications, 3 unread',exact=True).click()
    page.get_by_role('button',name='Mark all notifications read',exact=True).click()
    expect(page.get_by_role('button',name='Notifications, 0 unread',exact=True)).to_be_visible();page.keyboard.press('Escape')
    page.get_by_role('button',name='Open profile menu',exact=True).click();page.get_by_role('menuitem',name='Workspace details',exact=True).click()
    expect(page.get_by_role('dialog')).to_be_visible();page.keyboard.press('Escape')
    page.get_by_role('button',name='Refresh data',exact=True).click();expect(page.get_by_role('button',name='Refresh data',exact=True)).to_be_enabled()
    report['checks'].append('Notification acknowledgement, profile dialog and refresh')
    # Dates update every data section; explicit empty states.
    page.get_by_role('button',name='Date range: Last 30 days',exact=True).click()
    page.get_by_label('Start date',exact=True).fill('2026-12-20');page.get_by_label('End date',exact=True).fill('2026-12-01')
    page.get_by_role('button',name='Apply range',exact=True).click()
    expect(page.get_by_text('Choose an end date on or after the start date.',exact=True)).to_be_visible()
    page.keyboard.press('Escape');page.get_by_role('button',name='Date range: Last 30 days',exact=True).click()
    expect(page.get_by_label('Start date',exact=True)).to_have_value('2026-11-25')
    page.get_by_role('button',name='7 days',exact=True).click()
    expect(page.get_by_role('button',name='Date range: Last 7 days',exact=True)).to_be_visible()
    assert '14' in page.get_by_role('heading',name='Cohort monitoring').locator('..').inner_text()
    page.get_by_role('button',name='Date range: Last 7 days',exact=True).click()
    page.get_by_label('Start date',exact=True).fill('2027-02-01')
    page.get_by_label('End date',exact=True).fill('2027-02-10')
    page.get_by_role('button',name='Apply range',exact=True).click()
    expect(page.get_by_role('heading',name='No cohorts in this period',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='No review history in this period',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='No cohorts to classify',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='No activity in this period',exact=True)).to_be_visible()
    page.screenshot(path=str(OUT/'empty.png'),full_page=True,animations='disabled')
    page.get_by_role('button',name='Reset date range',exact=True).first.click()
    report['checks'].append('Date presets/custom range and empty states in every data section')
    # Authentication error and correct live adapter.
    page.get_by_role('button',name='Connect your API',exact=True).click();page.get_by_role('button',name='Live API',exact=False).click()
    page.get_by_role('textbox',name='Protocol ID',exact=True).fill('ui-live-protocol')
    page.get_by_label('API token',exact=True).fill('incorrect-token');page.get_by_role('button',name='Connect workspace',exact=True).click()
    expect(page.get_by_role('heading',name='Throughput unavailable',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Cohorts could not be loaded',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Breakdown unavailable',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Activity unavailable',exact=True)).to_be_visible()
    page.screenshot(path=str(OUT/'error.png'),full_page=True,animations='disabled')
    page.get_by_role('button',name='Update connection',exact=True).click();page.get_by_label('API token',exact=True).fill('dashboard-test-token')
    page.get_by_role('button',name='Connect workspace',exact=True).click()
    expect(page.get_by_role('button',name='Live validation cohort',exact=True)).to_be_visible()
    page.get_by_role('button',name='Live validation cohort',exact=True).click()
    page.get_by_role('button',name='Verify replay',exact=True).click()
    expect(page.get_by_text('Replay verified. The recorded inputs reproduce this saved decision.',exact=True)).to_be_visible();page.keyboard.press('Escape')
    # Hold one read request to examine the loading state without fake backend data.
    held=[];page.route('**/v1/dashboard?*',lambda route:held.append(route))
    page.reload(wait_until='domcontentloaded')
    expect(page.get_by_role('status',name='Loading section').first).to_be_visible()
    page.screenshot(path=str(OUT/'loading.png'),full_page=True,animations='disabled')
    deadline=time.monotonic()+5
    while not held:
     if time.monotonic()>deadline:raise RuntimeError('Read request was not intercepted')
     page.wait_for_timeout(20)
    held[0].continue_();page.unroute('**/v1/dashboard?*')
    expect(page.get_by_role('button',name='Live validation cohort',exact=True)).to_be_visible()
    report['checks'].append('Error/loading states, authenticated live protocol and scientific replay')
    # A malformed successful response must be a section error, not a render crash.
    page.route('**/v1/dashboard?*',lambda route:route.fulfill(status=200,content_type='application/json',body=json.dumps({'source':'live','cohorts':[{}],'activity':[]})))
    page.get_by_role('button',name='Refresh data',exact=True).click()
    expect(page.get_by_role('heading',name='Throughput unavailable',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Cohorts could not be loaded',exact=True)).to_be_visible()
    page.unroute('**/v1/dashboard?*');page.get_by_role('button',name='Refresh data',exact=True).click()
    expect(page.get_by_role('button',name='Live validation cohort',exact=True)).to_be_visible()
    report['checks'].append('Malformed API payload fails gracefully without a render crash')
    # Modal accessibility and reduced motion.
    page.get_by_role('button',name='Connection settings',exact=True).click()
    page.wait_for_timeout(220) # Measure stable, fully opaque dialog content, not an animation frame.
    page.add_script_tag(path=str(AXE));modal=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
    report['accessibility']['connection_dialog']=[{'id':v['id'],'impact':v['impact'],'targets':[n['target'] for n in v['nodes']]} for v in modal['violations']]
    page.keyboard.press('Escape');page.emulate_media(reduced_motion='reduce')
    assert page.get_by_role('button',name='Refresh data',exact=True).evaluate('(e)=>getComputedStyle(e).transitionDuration')=='0s'
    assert not errors,errors
    report['javascript_errors']=errors
    browser.close()
   with ResearchEngine(db) as e:assert e._db.execute('SELECT MAX(seq) FROM ql_ledger').fetchone()[0]==watermark,'Overview mutated the ledger'
   report['read_only_ledger']=True
   report['passed']=not any(report['accessibility'].values())
   (OUT/'verification.json').write_text(json.dumps(report,indent=2))
   assert report['passed'],report['accessibility']
   print('Dashboard interactions, states, live read-only data, replay, 4 responsive widths, dark/light themes and axe checks passed')
  finally:process.terminate();process.wait(timeout=15)

if __name__=='__main__':main()
