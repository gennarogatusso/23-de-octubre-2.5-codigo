"""Mete toda la version del navegador en un solo .html para mandar. Uso: un_solo_html.py <carpeta web> <salida.html>"""
import sys,re,base64,glob,os
W,O=sys.argv[1:3]; h=open(W+'/index.html').read(); js=re.search(r'<script type="module"[^>]*src="\./([^"]+)"[^>]*></script>',h); css=re.search(r'<link rel="stylesheet"[^>]*href="\./([^"]+)"[^>]*>',h); esc=lambda s:s.replace('</script','<\\/script')
J=esc(open(W+'/'+js.group(1)).read()); C=open(W+'/'+css.group(1)).read(); S=esc(open(glob.glob(W+'/assets/sintesis-*.js')[0]).read()); h=h.replace(js.group(0),'').replace(css.group(0),'<style>'+C+'</style>'); b=h.rindex('</body>')
with open(O,'w') as w:
    w.write(h[:b]+'<script type="text/plain" id="dato:sintesis.js">'+S+'</script>\n')
    for f in ['paquetes.json']+sorted(os.path.basename(q) for q in glob.glob(W+'/datos*.bin')+glob.glob(W+'/lamina*.jpg')): w.write(f'<script type="text/plain" id="dato:{f}">'+base64.b64encode(open(W+'/'+f,'rb').read()).decode()+'</script>\n')
    w.write('<script type="module">'+J+'</script>\n'+h[b:])
print(O,round(os.path.getsize(O)/1e6,1),'MB')
