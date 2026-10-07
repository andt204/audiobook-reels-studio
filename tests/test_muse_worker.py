import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock
import pytest
from backend.app.services.muse_worker import MuseWorker
from backend.app.services.muse_types import MuseJob,MuseResult,MuseConfig,MuseError
from backend.app.services import muse_worker as module,pipeline_runner

def test_headless_uses_full_chromium_with_desktop_viewport():
    worker=MuseWorker(headless=True,slow_mo=0)
    assert worker.launch_options()['channel']=='chromium'
    assert worker.launch_options()['headless'] is True
    assert worker.viewport_options()=={'viewport':{'width':1440,'height':1000}}
    headed=MuseWorker(headless=False)
    assert 'channel' not in headed.launch_options()
    assert headed.viewport_options()=={'no_viewport':True}

@pytest.mark.skipif(sys.platform!='win32',reason='Windows loop regression')
def test_isolated_context_parallel_pages_and_callbacks_from_selector_loop(monkeypatch):
    contexts=set();browsers=set();active=0;maximum=0
    async def exercise(page,job,cfg):
        nonlocal active,maximum
        contexts.add(id(page.context));browsers.add(id(page.context.browser));active+=1;maximum=max(maximum,active)
        try:
            await page.set_content('<title>smoke</title>')
            await cfg._on_event(job.video_id,'muse.sent','info',await page.title())
            await asyncio.sleep(.1)
            return MuseResult(job.dest_path,'src',{},'reply','https://muse.ai/chat/'+str(job.video_id),1)
        finally:active-=1;await page.close()
    monkeypatch.setattr(module,'run_job',exercise)
    monkeypatch.setattr(MuseWorker,'_load_cookies',lambda self:[])
    async def check():
        caller=asyncio.get_running_loop();messages=[]
        async def event(*args):
            assert asyncio.get_running_loop() is caller;messages.append(args)
        jobs=[MuseJob(i,'prompt',Path(str(i)+'.mp4')) for i in range(4)]
        results=await MuseWorker(headless=True,slow_mo=0).run_jobs(jobs,MuseConfig(max_concurrent=4),event)
        assert len(results)==4 and all(isinstance(r,MuseResult) for r in results)
        assert len(contexts)==4 and len(browsers)==1 and maximum==4 and len(messages)==4
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:runner.run(check())

@pytest.mark.asyncio
async def test_duplicate_pipeline_run_is_skipped(monkeypatch):
    entered,release=asyncio.Event(),asyncio.Event()
    async def process(repo):entered.set();await release.wait();return {'processed':1}
    monkeypatch.setattr(pipeline_runner,'_pipeline_lock',asyncio.Lock())
    monkeypatch.setattr(pipeline_runner,'_run_pipeline_step',process)
    first=asyncio.create_task(pipeline_runner.run_pipeline_step(None));await entered.wait()
    try:assert (await pipeline_runner.run_pipeline_step(None))['processed']==0
    finally:release.set();assert (await first)['processed']==1

@pytest.mark.asyncio
async def test_missing_required_selector_closes_page_and_cleans_part(tmp_path,monkeypatch):
    from backend.app.services.selectors import MuseSelectors
    monkeypatch.setattr(module,'SEL',MuseSelectors(assistant_msg=''))
    page=AsyncMock();page.url='https://muse.ai/'
    job=MuseJob(99,'prompt',tmp_path/'99.mp4');job.dest_path.with_suffix('.part').write_bytes(b'partial')
    with pytest.raises(MuseError) as error:await module.run_job(page,job,MuseConfig())
    assert error.value.error_type=='giao_dien_doi'
    page.goto.assert_awaited_once()
    assert not job.dest_path.with_suffix('.part').exists()
    page.close.assert_awaited_once()

@pytest.mark.skipif(sys.platform!='win32',reason='Windows Chromium regression')
def test_empty_log_and_hidden_previous_chat():
    from playwright.async_api import async_playwright
    from backend.app.services.muse_result import snapshot
    async def check():
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True)
            try:
                page=await browser.new_page()
                await page.set_content('<div role="log" aria-label="Chat messages"></div><textarea placeholder="Message"></textarea>')
                assert not await page.locator('[role="log"]').is_visible()
                assert (await snapshot(page))['texts']==[]
                await page.set_content('<section style="display:none"><div role="log" aria-label="Chat messages"><div data-message-role="assistant">old<video src="old.mp4"></video></div></div></section><div role="log" aria-label="Chat messages"><div data-message-role="user">prompt</div><div data-message-role="assistant">fresh<video src="fresh.mp4"></video></div></div>')
                result=await snapshot(page)
                assert result['texts']==['fresh']
                assert result['videos'][0][0]['src']=='fresh.mp4'
            finally:await browser.close()
    with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner:runner.run(check())

@pytest.mark.skipif(sys.platform!='win32',reason='Windows Chromium regression')
def test_send_confirmation_waits_for_connection_and_pending_message():
    from playwright.async_api import async_playwright
    async def check():
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True)
            try:
                page=await browser.new_page()
                await page.set_content('<div id="state">Connecting...</div><div id="pending">Still sending</div><div role="log" aria-label="Chat messages"><div data-message-role="user">test prompt</div></div>')
                waiting=asyncio.create_task(module.wait_send_confirmation(page,'test prompt',timeout=5))
                await asyncio.sleep(.3)
                assert not waiting.done()
                await page.locator('#state').evaluate("n=>n.remove()")
                await asyncio.sleep(.3)
                assert not waiting.done()
                await page.locator('#pending').evaluate("n=>n.remove()")
                await waiting
                await page.set_content('<p>Still sending</p>')
                with pytest.raises(MuseError) as error:
                    await module.wait_send_confirmation(page,'test prompt',timeout=.3)
                assert error.value.error_type=='muse_ket_noi_loi'
            finally:await browser.close()
    with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner:runner.run(check())


@pytest.mark.skipif(sys.platform!='win32',reason='Windows Chromium regression')
def test_interface_failure_does_not_cancel_submitted_sibling(monkeypatch):
    async def exercise(page,job,cfg):
        try:
            if job.video_id==1:
                await asyncio.sleep(.1)
                cfg._halt.set()
                raise MuseError('giao_dien_doi','missing selector')
            await asyncio.sleep(.4)
            return MuseResult(job.dest_path,'src',{},'reply','https://muse.ai/thread/test',1)
        finally: await page.close()
    monkeypatch.setattr(module,'run_job',exercise)
    monkeypatch.setattr(MuseWorker,'_load_cookies',lambda self:[])
    async def check():
        jobs=[MuseJob(i,'prompt',Path(str(i)+'.mp4')) for i in (1,2)]
        results=await MuseWorker(headless=True,slow_mo=0).run_jobs(jobs,MuseConfig(max_concurrent=2))
        assert isinstance(results[0],MuseError)
        assert isinstance(results[1],MuseResult)
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner: runner.run(check())
