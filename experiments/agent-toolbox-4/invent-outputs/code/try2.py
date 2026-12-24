from playwright.sync_api import sync_playwright
import numpy as np,answer
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge',headless=True); g=b.new_context(viewport={'width':412,'height':860},device_scale_factor=2.6).new_page()
    g.goto('file:///G:/strehl-work/tb4-invent-outputs/two-lights.html'); g.wait_for_timeout(2500)
    s=np.array(g.evaluate('()=>Array.from(mx.getImageData(0,0,460,600).data).filter((_,i)=>i%4==0)')).reshape(600,460)
    base=answer.share('x'); print('start map, page against python: mean diff %.4f max %.3f'%(abs(s/255-base).mean(),abs(s/255-base).max()))
    g.mouse.move(60,300); g.mouse.down(); [g.mouse.move(60+i*10,300+i*2) for i in range(25)]; g.mouse.up()
    g.click('#r',position={'x':30,'y':20}); g.mouse.move(100,480); g.mouse.down(); [g.mouse.move(100+i*10,480+i*3) for i in range(20)]; g.mouse.up()
    t=g.evaluate('()=>answer()'); s=np.array(g.evaluate('()=>Array.from(mx.getImageData(0,0,460,600).data).filter((_,i)=>i%4==0)')).reshape(600,460); m=answer.share(t); open('answer.txt','w').write(t)
    print('after two strokes: mean diff %.4f max %.3f; the strokes moved the map by up to %.2f'%(abs(s/255-m).mean(),abs(s/255-m).max(),abs(m-base).max())); b.close()
