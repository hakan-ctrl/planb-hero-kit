import sys, json, os, gc
from psd_tools import PSDImage
from PIL import Image
src, tema, out = sys.argv[1], sys.argv[2], sys.argv[3]
only = sys.argv[4] if len(sys.argv)>4 else None
psd = PSDImage.open(src)
def slug(s):
    tr=str.maketrans('ğüşıöçĞÜŞİÖÇ ','gusiocGUSIOC_')
    return ''.join(c for c in s.translate(tr) if c.isalnum() or c in '_-').strip('_')
man=[]
for ab in psd:
    if only and ab.name!=only: continue
    ax0,ay0,ax1,ay1 = ab.bbox; W,H=ax1-ax0,ay1-ay0
    d=os.path.join(out,ab.name); os.makedirs(os.path.join(d,'katmanlar'),exist_ok=True)
    i=0
    def walk(g, path):
        global i
        for l in g:
            if l.is_group():
                if l.name.strip().upper()=='ÜRÜN': continue
                walk(l, path+[l.name]); continue
            i+=1
            im=l.composite()
            ent={'sira':i,'grup':'/'.join(path),'ad':l.name,'tur':l.kind,'gorunur':l.visible,
                 'bbox_abs':list(l.bbox),'bbox_artboard':[l.bbox[0]-ax0,l.bbox[1]-ay0,l.bbox[2]-ax0,l.bbox[3]-ay0],
                 'opaklik':l.opacity,'karisim':str(l.blend_mode).split('.')[-1],'clip':l.clipping_layer}
            if im is not None:
                can=Image.new('RGBA',(W,H),(0,0,0,0))
                can.paste(im.convert('RGBA'),(l.bbox[0]-ax0,l.bbox[1]-ay0),im.convert('RGBA'))
                fn=f"{i:02d}_{slug('_'.join(path))}_{slug(l.name)}.png"
                can.save(os.path.join(d,'katmanlar',fn)); ent['png']=fn
                if l.kind in ('pixel','smartobject'):
                    fn2=fn.replace('.png','_tam.png'); im.convert('RGBA').save(os.path.join(d,'katmanlar',fn2)); ent['png_kirpilmamis']=fn2
            if l.kind=='smartobject':
                so=l.smart_object; ent['akilli_nesne']={'dosya':so.filename,'tur':so.filetype,'boyut':so.size if hasattr(so,'size') else None}
            man.append(dict(artboard=ab.name,**ent))
            del im; gc.collect()
    walk(ab,[])
    # ürünsüz bileşik
    for g in ab:
        if g.is_group() and g.name.strip().upper()=='ÜRÜN': g.visible=False
    comp=psd.composite(viewport=ab.bbox, force=True,
        layer_filter=lambda l: l.is_visible() and any(a is ab for a in [l]+list(_anc(l))) ) if False else None
    comp=ab.composite(force=True)
    print(ab.name, comp.size, (W,H))
    if comp.size!=(W,H):
        comp=comp.crop((0,0,W,H))
    comp.convert('RGB').save(os.path.join(d,f'bilesik_urunsuz_{ab.name}.png'))
    del comp; gc.collect()
mf=os.path.join(out,'katmanlar.json')
old=json.load(open(mf)) if os.path.exists(mf) else []
old=[m for m in old if not any(m['artboard']==x['artboard'] for x in man)]
json.dump(old+man,open(mf,'w'),ensure_ascii=False,indent=1)
print(len(man),'katman')
