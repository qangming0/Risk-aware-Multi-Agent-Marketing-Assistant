// Capture the actual Streamlit app with the project's installed Playwright and Chrome.
// node scripts/capture-ui.mjs [--before] [--url http://127.0.0.1:8501]
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import assert from 'node:assert/strict';

const before = process.argv.includes('--before');
const urlIndex = process.argv.indexOf('--url');
const url = urlIndex >= 0 ? process.argv[urlIndex + 1] : 'http://127.0.0.1:8501';
const phase = before ? 'before' : 'after';
const outputIndex = process.argv.indexOf('--output');
const output = resolve(outputIndex >= 0 ? process.argv[outputIndex + 1] : `docs/ui-review/${phase}`);
await mkdir(output, { recursive: true });
let server, browser;
try {
  if (urlIndex < 0) {
    const source = before ? 'docs/ui-review/app.before.py' : 'app.py';
    server = spawn('.venv/bin/python', ['-m', 'streamlit', 'run', source,
      '--server.headless', 'true', '--server.address', '127.0.0.1',
      '--server.port', '8501', '--browser.gatherUsageStats', 'false'], {
      env: { ...process.env, PYTHONPATH: process.cwd() }, stdio: ['ignore', 'pipe', 'pipe'],
    });
    let logs = '';
    server.stderr.on('data', chunk => { logs += chunk; });
    let ready = false;
    for (let i = 0; i < 30; i++) {
      if (server.exitCode !== null) throw new Error(`Streamlit failed: ${logs.slice(-1500)}`);
      try { ready = (await fetch(`${url}/_stcore/health`)).ok; } catch {}
      if (ready) break;
      await delay(400);
    }
    if (!ready) throw new Error('Streamlit did not become ready within 12 seconds');
  }
  browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
    headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const problems = [], checks = [];
  const audit = async (page, label) => {
    const result = await page.evaluate(() => {
      const visible = el => el.checkVisibility() && !el.closest('[data-collapsed="true"]') && el.getBoundingClientRect().width > 0;
      const channels = color => (color.match(/[\d.]+/g) || []).map(Number);
      const blend = (fg, bg) => fg.slice(0,3).map((v,i)=>v*(fg[3]??1)+bg[i]*(1-(fg[3]??1)));
      const background = el => {const layers=[]; for(let p=el;p;p=p.parentElement){const c=channels(getComputedStyle(p).backgroundColor);layers.push(c);if((c[3]??1)===1)break;}return layers.reverse().reduce((bg,fg)=>blend(fg,bg),[252,251,249]);};
      const luminance = rgb => rgb.map(v=>{v/=255;return v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4;}).reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
      const issues=[];
      for(const el of document.querySelectorAll('p,span,small,strong,b,h1,h2,h3,h4,label,summary')){
        if(!visible(el) || ![...el.childNodes].some(node=>node.nodeType===3&&node.textContent.trim()))continue;
        const r=el.getBoundingClientRect();if(r.bottom<=60||r.top>=innerHeight||r.right<0||r.left>innerWidth)continue;
        const s=getComputedStyle(el);if(s.opacity==='0'||el.closest('button:disabled'))continue;
        const bg=background(el),fg=blend(channels(s.color),bg),a=luminance(fg),b=luminance(bg);
        const ratio=(Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
        const large=parseFloat(s.fontSize)>=24||(parseFloat(s.fontSize)>=18.66&&parseInt(s.fontWeight)>=700);
        if(ratio < (large?3:4.5))issues.push({text:el.textContent.trim().slice(0,70),ratio:Number(ratio.toFixed(2)),color:s.color,background:bg});
      }
      return {contrast:issues,missingLabels:[...document.querySelectorAll('textarea,input[type="text"]')].filter(el=>visible(el)&&!el.getAttribute('aria-label')&&!el.labels?.length).map(el=>el.tagName),overflow:document.querySelector('[data-testid="stMain"]').scrollWidth>document.querySelector('[data-testid="stMain"]').clientWidth};
    });
    checks.push({accessibility:label,...result});
    if(result.contrast.length)problems.push(`${label}: ${result.contrast.length} text contrast findings`);
    if(result.missingLabels.length)problems.push(`${label}: unnamed inputs`);
    if(result.overflow)problems.push(`${label}: horizontal overflow`);
  };
  for (const [width, height] of [[1440, 900], [1280, 800], [1920, 1080], [1024, 768], [820, 1180], [768, 1024], [390, 844], [320, 740]]) {
    const page = await browser.newPage({ viewport: { width, height }, reducedMotion: 'reduce' });
    page.on('pageerror', error => problems.push(`${width}: ${error.message}`));
    await page.goto(url);
    await page.getByRole('textbox').waitFor();
    const coach = page.getByRole('button', {name:"Don't show again",exact:true});
    if (await coach.isVisible()) await coach.click();
    await page.evaluate(() => document.fonts.ready);
    await page.getByRole('heading', { name: 'Marketing cho quán cà phê của bạn' }).waitFor();
    if (!before) {
      const icons = await page.locator('.role-icon').evaluateAll(els=>els.map(el=>({width:el.getBoundingClientRect().width,font:getComputedStyle(el).fontFamily})));
      assert.ok(icons.length >= 13 && icons.every(icon=>icon.width <= 24 && icon.font.includes('Material Symbols Rounded')),`${width}: role icons must render as glyphs`);
      assert.equal(await page.locator('[data-testid="stSidebar"]').getAttribute('data-collapsed'), width <= 768 ? 'true' : 'false', `${width}: initial sidebar`);
      assert.equal(await page.locator('.requirement').count(), 8);
      await page.locator('.requirement summary').first().click();
      assert.equal(await page.locator('.requirement').first().getAttribute('open'), '');
      await page.locator('.requirement summary').first().click();
      await page.getByRole('heading', {name:'Cuộc trò chuyện', exact:true}).scrollIntoViewIfNeeded();
    }
    await page.evaluate(() => {document.querySelector('[data-testid="stMain"]').scrollTop=0;});
    await page.mouse.move(0,0);
    await page.screenshot({ path: `${output}/empty-${width}.png`, fullPage: true });
    if (!before) await audit(page, `empty-${width}`);
    if (!before && width < 576) {
      await page.getByRole('button', { name: 'Expand sidebar' }).click();
      await page.getByRole('button', { name: 'Cuộc trò chuyện mới' }).waitFor({state:'visible'});
      await page.waitForFunction(()=>Math.abs(document.querySelector('[data-testid="stSidebar"]').getBoundingClientRect().width-innerWidth)<2);
      await page.screenshot({path:`${output}/sidebar-${width}.png`});
      await page.getByRole('button', {name:'Collapse sidebar'}).click();
    }
    await page.getByRole('textbox').fill('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster');
    await page.getByRole('textbox').press('Enter');
    await page.getByRole('button', { name: 'Tải execution trace JSON' }).waitFor();
    await page.getByRole('textbox').blur();
    await page.screenshot({ path: `${output}/conversation-${width}.png`, fullPage: true });
    if (!before) {
      assert.equal(await page.locator('.budget-summary').count(),1);
      await page.locator('.budget-summary').scrollIntoViewIfNeeded();
      await page.screenshot({path:`${output}/budget-${width}.png`,fullPage:true});
      await audit(page,`budget-${width}`);
      await page.getByRole('tab', {name:'Yêu cầu', exact:true}).scrollIntoViewIfNeeded();
      await page.screenshot({path:`${output}/requirements-${width}.png`,fullPage:true});
      await audit(page,`requirements-${width}`);
      if (width <= 390) {
        await page.locator('.requirement').last().scrollIntoViewIfNeeded();
        await page.screenshot({path:`${output}/requirements-end-${width}.png`,fullPage:true});
        await audit(page,`requirements-end-${width}`);
      }
      for (const [name, file] of [['Tiến trình', 'trace'], ['Sản phẩm', 'artifacts']]) {
        await page.getByRole('tab', { name }).click();
        await page.getByRole('tab', { name }).scrollIntoViewIfNeeded();
        if (name === 'Sản phẩm') {
          await page.locator('[data-testid="stImage"] img').waitFor();
          await page.locator('[data-testid="stImage"] img').evaluate(img => img.decode());
        }
        await page.screenshot({ path: `${output}/${file}-${width}.png`, fullPage: true });
        await audit(page,`${file}-${width}`);
      }
      const layout = await page.evaluate(() => {
        const rect = selector => { const r=document.querySelector(selector).getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; };
        const main=document.querySelector('[data-testid="stMain"]');
        return {overflow:document.documentElement.scrollWidth>innerWidth || main.scrollWidth>main.clientWidth,
          conversation:rect('.st-key-conversation'), inspector:rect('.st-key-inspector'),
          clipped:[...document.querySelectorAll('.requirement summary, [role="tab"], [data-testid="stButton"] button')].filter(el=>!el.closest('[data-collapsed="true"]') && el.getBoundingClientRect().width && el.scrollWidth>el.clientWidth+2).map(el=>el.textContent)};
      });
      if (layout.overflow) problems.push(`${width}: horizontal overflow`);
      if (layout.clipped.length) problems.push(`${width}: clipped controls: ${layout.clipped.join(', ')}`);
      if (width <= 1100 && layout.inspector.y <= layout.conversation.y) problems.push(`${width}: inspector did not stack`);
      if (width <= 768 && layout.conversation.x > 40) problems.push(`${width}: collapsed sidebar leaves empty space`);
      checks.push({width,height,...layout});
      if (width === 1440) {
        await page.getByRole('tab',{name:'Tiến trình',exact:true}).click();
        assert.equal(await page.locator('.event-disclosure ol > li').count(),22);
        assert.equal(await page.locator('.action-revision').count(),1);
        await page.locator('.action-revision').scrollIntoViewIfNeeded();
        await page.screenshot({path:`${output}/revision-1440.png`,fullPage:true});
        await page.locator('.timeline-group').last().scrollIntoViewIfNeeded();
        await page.screenshot({path:`${output}/outcome-1440.png`,fullPage:true});
        await page.locator('.event-disclosure > summary').first().click();
        await page.screenshot({path:`${output}/raw-events-1440.png`,fullPage:true});
        await page.getByRole('tab',{name:'Yêu cầu',exact:true}).click();
        await page.locator('.requirement > summary').first().focus();
        await page.keyboard.press('Enter');
        assert.equal(await page.locator('.requirement').first().getAttribute('open'),'');
        const focus=await page.locator('.requirement > summary').first().evaluate(el=>({width:getComputedStyle(el).outlineWidth,style:getComputedStyle(el).outlineStyle}));
        assert.equal(focus.width,'2px');assert.equal(focus.style,'solid');
        await page.screenshot({path:`${output}/keyboard-focus-1440.png`,fullPage:true});
        await page.keyboard.press('Enter');
        const toggle=page.getByLabel('Hiện chi tiết',{exact:true});
        await toggle.focus();await page.keyboard.press('Space');
        await page.locator('.st-key-inspector').waitFor({state:'detached'});
        await page.screenshot({path:`${output}/inspector-hidden-1440.png`,fullPage:true});
        await toggle.focus();await page.keyboard.press('Space');
        await page.locator('.st-key-inspector').waitFor();
        await page.getByRole('tab',{name:'Sản phẩm',exact:true}).click();
        await page.getByRole('button',{name:'Phóng to hình ảnh',exact:true}).click();
        await page.getByRole('dialog').waitFor();
        await page.getByRole('dialog').locator('img').evaluate(img=>img.decode());
        await page.screenshot({path:`${output}/image-expanded-1440.png`,fullPage:true});
        await audit(page,'image-expanded-1440');
        await page.keyboard.press('Escape');
        await page.getByRole('dialog').waitFor({state:'detached'});
        for (const name of ['Tải hình ảnh', 'Tải execution trace JSON']) {
          const downloadEvent = page.waitForEvent('download');
          await page.getByRole('button', {name,exact:true}).click();
          const download = await downloadEvent;
          assert.equal(await download.failure(),null);
          await download.saveAs(`${output}/${download.suggestedFilename()}`);
        }
        const field=page.getByRole('textbox');
        await field.fill('Nghiên cứu thị trường cà phê');
        await field.press('Enter');
        await page.waitForFunction(()=>document.querySelectorAll('[data-testid="stChatMessage"]').length===4);
        await page.getByRole('button',{name:'Cuộc trò chuyện mới',exact:true}).click();
        await page.getByRole('button',{name:'Viết nội dung',exact:true}).waitFor();
        await page.getByRole('button',{name:'Viết nội dung',exact:true}).click();
        await page.getByRole('button',{name:'Tải execution trace JSON'}).waitFor();
        assert.equal(await page.locator('[data-testid="stChatMessage"]').count(),2);
        assert.equal(await page.locator('.budget-summary').count(),0);
        await page.screenshot({path:`${output}/caption-1440.png`,fullPage:true});
        await page.getByRole('button',{name:'Cuộc trò chuyện mới',exact:true}).click();
        await page.getByRole('button',{name:'Lập kế hoạch',exact:true}).waitFor();
        await field.fill('Giảm giá 70% có bị lỗ không?');
        await field.press('Enter');
        await page.getByRole('button',{name:'Tải execution trace JSON'}).waitFor();
        assert.equal(await page.locator('.budget-summary').count(),0);
        await page.locator('.risk-items').scrollIntoViewIfNeeded();
        await page.screenshot({path:`${output}/unknown-cost-1440.png`,fullPage:true});
        await audit(page,'unknown-cost-1440');
        await page.getByRole('button',{name:'Cuộc trò chuyện mới',exact:true}).click();
        await page.getByRole('button',{name:'Lập kế hoạch',exact:true}).waitFor();
        await field.fill('Marketing truyền miệng là gì?');
        await field.press('Enter');
        await page.getByRole('button',{name:'Tải execution trace JSON'}).waitFor();
        assert.equal(await page.locator('.budget-summary, .result-facts').count(),0);
        await page.screenshot({path:`${output}/direct-1440.png`,fullPage:true});
        await page.getByRole('button',{name:'Cuộc trò chuyện mới',exact:true}).click();
        await page.getByRole('button',{name:'Lập kế hoạch',exact:true}).waitFor();
        await field.fill('Lập kế hoạch marketing khi thiếu bằng chứng');
        await field.press('Enter');
        await page.getByRole('button',{name:'Tải execution trace JSON'}).waitFor();
        await page.getByRole('tab',{name:'Tiến trình',exact:true}).click();
        await page.locator('.action-reroute').waitFor();
        await page.locator('.action-reroute').scrollIntoViewIfNeeded();
        await page.screenshot({path:`${output}/collaboration-1440.png`,fullPage:true});
        await field.fill('Hãy chạy quảng cáo bằng 5 triệu');
        await field.press('Enter');
        await page.locator('.state-blocked').waitFor();
        await page.getByRole('tab',{name:'Yêu cầu',exact:true}).click();
        await page.screenshot({path:`${output}/blocked-1440.png`,fullPage:true});
        await page.getByText('Live (API thật)',{exact:true}).click();
        await page.getByRole('button',{name:'Viết nội dung',exact:true}).waitFor();
        assert.equal(await page.locator('[data-testid="stChatMessage"]').count(),0);
        checks.push({interactions:'poster and trace downloads, follow-up, reset, suggestion without budget, real revision and rerouting, raw events, keyboard disclosure and inspector toggle, image dialog, policy block, Live mode reset passed'});
      }
    }
    await page.close();
  }
  await writeFile(`${output}/results.json`, JSON.stringify({ phase, problems, checks }, null, 2));
  if (problems.length) throw new Error(problems.join('\n'));
  console.log(`Captured ${phase} application at eight widths: ${output}`);
} catch (error) {
  if (browser) {
    for (const context of browser.contexts()) for (const page of context.pages()) {
      try {await page.screenshot({path:`${output}/failure.png`,fullPage:true});console.error((await page.locator('body').innerText()).slice(0,4000));} catch {}
    }
  }
  console.error(error.message);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
  if (server) server.kill('SIGTERM');
}
