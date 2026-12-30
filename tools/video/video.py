"""Hace un video vertical (17.5 s, 1080x1920) filmando una página de ejemplo real con su chat.
Uso: python3 tools/video/video.py config.json marca/AAAA-MM-DD-N.mp4 [--prueba]
--prueba solo guarda /tmp/prueba.png con 8 cuadros para revisarlos antes.
Deja también <salida>.ligero.mp4 y <salida>.jpg en /tmp (copia ligera y portada).
config.json: {"carpeta":"ejemplo-el-fogon","hora":"10:42 PM","pregunta":"Are you open Sunday?",
 "textos":[["10:42 PM.\\nYou're *closed.*","Son las 10:42 pm. Ya cerraste."],["...","..."],["...","..."],["...","..."]],
 "final":["We'll build yours.\\n*Free preview.*","You only pay if you like it.\\nTe hacemos una muestra gratis."]}
Cada texto grande lleva 2 renglones de máximo 16 letras; *así* va en amarillo. La pregunta: máximo 26 letras y que el chat de esa página sí la conteste bien.
"""
import sys,json,subprocess,threading,http.server,functools,os,wave
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
R0=Path(__file__).resolve().parents[2];FPS=30;D=17.5
def sonido(f):
    R=44100;N=int(R*D);a=np.zeros(N);t=np.arange(N)/R
    def add(x,at,g):
        i=int(at*R)
        if i<N:x=x[:N-i];a[i:i+len(x)]+=x*g
    def tone(h,d,k):
        q=np.arange(int(R*d))/R;return(np.sin(2*np.pi*h*q)+.25*np.sin(4*np.pi*h*q))*np.exp(-q*k)*np.minimum(1,q*200)
    ch=[[220,261.6,329.6],[174.6,220,261.6],[261.6,329.6,392],[196,246.9,293.7]];b=.6
    for i in range(8):
        c=ch[i%4];q=np.arange(int(R*b*4.4))/R;e=np.minimum(1,q*2)*np.minimum(1,np.maximum(0,(b*4.4-q)*3))
        add(sum(np.sin(2*np.pi*h*q)+.3*np.sin(4*np.pi*h*q) for h in c)*e,i*b*4,.035)
        for j in range(8):add(tone(c[[0,1,2,1][j%4]]*2,.5,7),i*b*4+j*b/2,.05)
        for j in range(4):
            q=np.arange(int(R*.2))/R;add(np.sin(2*np.pi*(95*q-120*q*q))*np.exp(-q*18),i*b*4+j*b,.16)
    add(tone(1046,.6,6),.4,.28);add(tone(1568,.8,5),.52,.24)
    for x in(2.4,6.2,8.1,10.95):add(tone(700,.09,45),x,.35)
    rng=np.random.default_rng(1)
    for x in np.arange(6.85,8,.075):add(rng.normal(size=900)*np.exp(-np.arange(900)/110),x,.035)
    add(tone(880,.5,8),8.75,.22);add(tone(1318,.6,7),13.8,.2);a*=np.minimum(1,(D-t)*1.2);a/=abs(a).max()/.8
    w=wave.open(f,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(R);w.writeframes((a*32767).astype('<i2').tobytes())
def main(cfg,out,prueba):
    C=json.load(open(cfg));assert (R0/C['carpeta']/'index.html').exists() and len(C['textos'])==4
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(s,*a):pass
    s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(R0)));threading.Thread(target=s.serve_forever,daemon=True).start();u=f'http://127.0.0.1:{s.server_port}/'
    with sync_playwright() as p:
        x=next((e for e in('/usr/bin/google-chrome','/usr/bin/chromium') if os.path.exists(e)),None);b=p.chromium.launch(**({'executable_path':x} if x else {}));g=b.new_page(viewport={'width':1080,'height':1920});er=[];g.on('pageerror',lambda e:er.append(str(e)))
        g.route('**/*',lambda r:r.continue_() if r.request.url.startswith(u) else r.abort());g.goto(u+'tools/video/v.html');g.evaluate('c=>pon(c)',C);g.wait_for_timeout(800);g.evaluate('init()')
        if prueba:
            o=Image.new('RGB',(4*405,2*720))
            for n,t in enumerate([1.2,2.4,3.9,7.6,9.6,12.2,13.9,16]):
                g.evaluate('t=>fr(t)',t);g.wait_for_timeout(550);g.screenshot(path='/tmp/_c.jpg',type='jpeg');o.paste(Image.open('/tmp/_c.jpg').resize((400,711)),((n%4)*405,(n//4)*720))
            o.save('/tmp/prueba.png');print('mira /tmp/prueba.png',er);return
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','/tmp/_v.mp4'],stdin=subprocess.PIPE)
        for i in range(int(D*FPS)):
            t=i/FPS;g.evaluate('t=>fr(t)',t)
            if abs(t-8.7)<.017:g.wait_for_timeout(600)
            ff.stdin.write(g.screenshot(type='jpeg',quality=92))
        ff.stdin.close();assert ff.wait()==0 and not er,er
    sonido('/tmp/_s.wav');n=Path(out).stem;q=['ffmpeg','-y','-loglevel','error']
    subprocess.run(q+['-i','/tmp/_v.mp4','-i','/tmp/_s.wav','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],check=True)
    subprocess.run(q+['-i',out,'-vf','scale=540:-2','-c:v','libx264','-crf','27','-preset','veryfast','-c:a','aac','-b:a','80k','-movflags','+faststart',f'/tmp/{n}.ligero.mp4'],check=True)
    subprocess.run(q+['-ss','9.5','-i',out,'-frames:v','1','-vf','scale=540:-2',f'/tmp/{n}.jpg'],check=True);print('listo',out,f'/tmp/{n}.ligero.mp4',f'/tmp/{n}.jpg')
if __name__=='__main__':main(sys.argv[1],sys.argv[2],'--prueba' in sys.argv)
