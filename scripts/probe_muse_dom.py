"""Read-only DOM discovery; never submits prompts or exports authentication data."""
import asyncio
import json
import argparse
from pathlib import Path
from playwright.async_api import async_playwright
from backend.app.services.muse_worker import MuseWorker

async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--headed',action='store_true')
    parser.add_argument('--keep-open',type=int,default=0)
    parser.add_argument('--side-chat',action='store_true')
    args=parser.parse_args()
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=not args.headed)
        try:
            context=await browser.new_context()
            await context.add_cookies(MuseWorker()._load_cookies())
            page=await context.new_page()
            await page.goto('https://muse.ai/',wait_until='domcontentloaded',timeout=45000)
            await page.wait_for_timeout(15000)
            result=await page.evaluate('''() => ({
              chatRoots: document.querySelectorAll('[role="log"][aria-label="Chat messages"]').length,
              inputs: document.querySelectorAll('textarea[placeholder="Message"]').length,
              connecting: document.body.innerText.includes('Connecting'),
              login: !!document.querySelector('input[type="password"]'),
              videos: [...document.querySelectorAll('video')].map(v=>{
                const chain=[]; let n=v;
                for(let i=0;n && i<22;i++,n=n.parentElement){
                  const attrs={};
                  for(const a of n.attributes){
                    if(['role','aria-label','data-testid','data-message-role','data-role','data-hatch-markdown-streaming','data-message-id','data-thread-id','data-chat-id'].includes(a.name))
                      attrs[a.name]=a.value;
                  }
                  chain.push({tag:n.tagName,attrs,classes:n.className});
                } return chain;
              })
            })''')
            print(json.dumps(result,ensure_ascii=False))
            if args.side_chat:
                before=page.url.split('?')[0]
                await page.locator('button[aria-label="New side chat"]').click()
                await page.wait_for_timeout(4000)
                print(json.dumps({'before_url':before,'after_url':page.url.split('?')[0],
                    'identity_nodes':await page.evaluate('''() => [...document.querySelectorAll('*')].flatMap(n=>{
                      const attrs={};
                      for(const a of n.attributes) if(/^data-.*(thread|chat|conversation)/.test(a.name)) attrs[a.name]=a.value;
                      return Object.keys(attrs).length ? [{tag:n.tagName,attrs}] : [];
                    }).slice(0,80)''')},ensure_ascii=False))
            if args.keep_open:
                await page.wait_for_timeout(args.keep_open*1000)
        finally:
            await browser.close()

if __name__=='__main__':
    asyncio.run(main())
