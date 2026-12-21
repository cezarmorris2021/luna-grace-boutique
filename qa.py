from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import threading, os,re,json,shutil,hashlib,urllib.request
os.chdir(Path(__file__).parent/'public')
srv=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='https://firstdrop-fieldguide.vercel.app/'
for remote,local in [('', 'index.html'),('styles.css?v=fieldguide8a','styles.css'),('app.js?v=fieldguide8','app.js')]:
 with urllib.request.urlopen(url+remote,timeout=20) as response:
  assert response.status==200, remote
  assert hashlib.sha256(response.read()).hexdigest()==hashlib.sha256(Path(local).read_bytes()).hexdigest(),remote
  assert response.headers.get('X-Content-Type-Options')=='nosniff', remote
  assert "frame-ancestors 'none'" in response.headers.get('Content-Security-Policy',''), remote
print('LIVE: HTML, CSS, JS, exact candidate bytes, security headers verified')
checks=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 for w in [320,360,390,620,720,860,1024,1440]:
  page=b.new_page(viewport={'width':w,'height':850},accept_downloads=True)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#status').textContent.includes('15 of 15')")
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,page.evaluate('document.documentElement.scrollWidth'))
  assert page.evaluate("""()=>{const a=document.querySelector('.hero-caption').getBoundingClientRect(), b=document.querySelector('.hero-index').getBoundingClientRect();return a.right<=b.left+1||a.top>=b.bottom-1||a.bottom<=b.top+1||a.left>=b.right-1}"""),f'hero caption overlap at {w}'
  assert page.locator('.program-card:visible').count()==15
  assert page.locator('.program-card .source-link').count()==15
  assert page.locator('.program-card .source-link').evaluate_all("links=>links.every(l=>l.href.startsWith('https://')&&l.target==='_blank'&&l.rel.includes('noopener'))")
  page.locator('#hero-paid').click()
  assert page.locator('.program-card:visible').count()==4
  page.locator('#reset-all').click()
  page.locator('button[data-shortcut=local]').first.click()
  assert page.locator('.program-card:visible').count()==1 and 'PROSENSE' in page.locator('.program-card:visible').inner_text()
  page.locator('#reset-all').click()
  page.locator('#access').select_option('invite')
  assert page.locator('.program-card:visible').count()==2
  page.locator('#reset-all').click()
  page.locator('#search').fill('brooks')
  assert page.locator('.program-card:visible').count()==1
  page.locator('.program-card:visible .bookmark').click()
  assert page.locator('#saved-count').inner_text()=='1'
  page.locator('.program-card:visible .card-track').click()
  assert page.locator('#tracker-dialog').is_visible()
  row=page.locator('.tracker-row[data-id=fd-11]')
  row.locator('select').select_option('Applied')
  row.locator('input[type=date]').fill('2020-01-01')
  row.locator('textarea').fill('=1+1, test notes')
  page.locator('#tracker-filter').select_option('due')
  assert page.locator('.tracker-row').count()==1
  with page.expect_download() as d:page.locator('#export-tracker').click()
  csv=Path(d.value.path()).read_text(encoding='utf-8-sig')
  assert "'=1+1, test notes" in csv and 'BROOKS' in csv
  page.locator('#close-tracker').click()
  page.reload(wait_until='domcontentloaded')
  assert page.locator('#saved-count').inner_text()=='1'
  assert page.locator('#side-active').inner_text()=='1' and page.locator('#side-due').inner_text()=='1'
  page.locator('#saved').click()
  assert page.locator('.program-card:visible').count()==1
  page.locator('#reset-all').click()
  page.locator('#sort').select_option('az')
  assert page.locator('.program-card:visible .brand-kicker').first.inner_text()=='ADIDAS'
  page.locator('#match-category').select_option('Food & beverages')
  page.locator('#match-type').select_option('paid')
  page.locator('#match').click()
  assert page.locator('.program-card:visible').count()==2
  page.locator('#reset-all').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
  assert not errors,errors
  page.evaluate('window.scrollTo(0,0)')
  if w in (320,390,1440):page.screenshot(path=f'../qa-{w}.png',animations='disabled',timeout=15000)
  checks.append({'width':w,'layout':'pass','search/filter/sort':'pass','save/status/date/note/download/persistence':'pass','errors':errors,'imageLoaded':page.locator('img').evaluate_all('imgs=>imgs.filter(i=>i.complete&&i.naturalWidth>0).length')})
  page.close()
 b.close()
print(json.dumps(checks,indent=2));srv.shutdown()
