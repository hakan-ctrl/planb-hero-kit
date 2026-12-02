import json, re, sys, numpy as np
def _d(o):
    v=getattr(o,'value',o)
    if isinstance(v,(bytes,)): v=v.decode('utf-8','replace')
    return v if isinstance(v,(int,float,str,bool,list,dict)) else str(v)

from PIL import Image
from psd_tools import PSDImage
KOK='/home/claude/meta-kreatif/brands/blue-diamond/kasim2026'
SRC={'A':'/mnt/user-data/uploads/BLUE_HERO_ŞABLON.psd','B':'/mnt/user-data/uploads/BLUE_HERO_ŞABLON__4_.psd'}
AB={'1080x1080_meta':'1x1','1080x1350_meta':'4x5','1080x1920_meta_story':'9x16_story','1080x1920_meta_reels':'9x16_reels'}
def slug(s):
    t=str.maketrans('ÇĞİÖŞÜçğıöşü','CGIOSUcgiosu'); s=s.translate(t).lower()
    return re.sub(r'[^a-z0-9]+','_',s).strip('_')[:40]
def gradyan_bant(l, im):
    # GradientOverlay: dogrusal, aci 0, olcek %90, katmana hizali, 3 durak
    d=l.effects[0].descriptor[b'Grad']; cl=d[b'Clrs']
    stops=[(float(c[b'Lctn'])/4096, np.array([float(c[b'Clr '][b'Rd  ']),float(c[b'Clr '][b'Grn ']),float(c[b'Clr '][b'Bl  '])])) for c in cl]
    w,h=im.size; sc=float(l.effects[0].descriptor[b'Scl '])/100
    x=(np.arange(w)+0.5)/w; t=np.clip((x-0.5)/sc+0.5,0,1)
    xs=[s[0] for s in stops]; rgb=np.stack([np.interp(t,xs,[s[1][k] for s in stops]) for k in range(3)],-1)
    a=np.array(im.convert('RGBA'))[...,3]
    out=np.dstack([np.repeat(rgb[None],h,0).round().astype(np.uint8),a])
    return Image.fromarray(out,'RGBA')
def run_props(l):
    es=l.engine_dict; rd=l.resource_dict; fonts=[x['Name'] for x in rd['FontSet']]
    txt=l.text; runs=[]; pos=0
    sc=float(l.transform[0]); scy=float(l.transform[3])
    for r,n in zip(es['StyleRun']['RunArray'],es['StyleRun']['RunLengthArray']):
        s=r['StyleSheet']['StyleSheetData']; col=s.get('FillColor',{}).get('Values')
        runs.append({'metin':txt[pos:pos+n].replace('\r','\n'),'font':fonts[s.get('Font',0)],
          'punto_ham':round(float(s.get('FontSize',0)),3),'punto_px':round(float(s.get('FontSize',0))*sc,2),
          'renk_rgb':[round(float(c)*255) for c in col[1:]] if col else None,
          'renk_hex':('#%02X%02X%02X'%tuple(round(float(c)*255) for c in col[1:])) if col else None,
          'tracking':s.get('Tracking',0),'leading_ham':float(s['Leading']) if 'Leading' in s else None,
          'leading_px':round(float(s['Leading'])*sc,2) if 'Leading' in s else None,'auto_leading':bool(s.get('AutoLeading',True)),
          'faux_bold':bool(s.get('FauxBold',False)),'faux_italic':bool(s.get('FauxItalic',False)),
          'baseline_shift':float(s.get('BaselineShift',0)),'horizontal_scale':float(s.get('HorizontalScale',1)),'font_caps':s.get('FontCaps',0)})
        pos+=n
    hz={0:'sol',1:'sag',2:'orta',3:'iki_yana'}
    par=[]
    for r in es['ParagraphRun']['RunArray']:
        pp=r['ParagraphSheet']['Properties']; par.append(hz.get(int(pp.get('Justification',0)),str(pp.get('Justification'))))
    return runs, sorted(set(par)), [round(float(v),4) for v in l.transform]
katman_listesi={}
for tag,f in SRC.items():
    p=PSDImage.open(f); olcum=[]; katman_listesi[tag]={}
    for ab in p:
        fmt=AB[ab.name]; x0,y0,x1,y1=ab.bbox; W,H=x1-x0,y1-y0
        klas=f'{KOK}/{tag}/{fmt}'; import os; os.makedirs(f'{klas}/katmanlar',exist_ok=True)
        tuval_tum=Image.new('RGBA',(W,H),(0,0,0,0)); tuval_metinsiz=tuval_tum.copy(); liste=[]
        sira=0
        for l in ab.descendants():
            if l.is_group(): continue
            urun = l.kind=='pixel' and l.parent.name=='ÜRÜN'
            if urun:
                liste.append({'katman':l.name,'grup':l.parent.name,'tur':l.kind,'bbox_artboard':[l.bbox[0]-x0,l.bbox[1]-y0,l.bbox[2]-x0,l.bbox[3]-y0],'dosya':None,'not':'ürün yer tutucusu (zeminli tam sahne fotoğrafı), alınmadı'}); continue
            sira+=1
            im=l.composite()
            if im is None: continue
            im=im.convert('RGBA')
            if l.kind=='solidcolorfill' and l.effects and l.effects.enabled: im=gradyan_bant(l,im)
            c=Image.new('RGBA',(W,H),(0,0,0,0)); c.alpha_composite(im,(l.bbox[0]-x0,l.bbox[1]-y0)) if (l.bbox[0]-x0>=0 and l.bbox[1]-y0>=0) else c.paste(im,(l.bbox[0]-x0,l.bbox[1]-y0),im)
            ad=f'{sira:02d}_{slug(l.parent.name)}_{slug(l.name)}.png'; c.save(f'{klas}/katmanlar/{ad}')
            tuval_tum.alpha_composite(c)
            if l.kind!='type': tuval_metinsiz.alpha_composite(c)
            ent={'katman':l.name,'grup':l.parent.name,'tur':l.kind,'bbox_artboard':[l.bbox[0]-x0,l.bbox[1]-y0,l.bbox[2]-x0,l.bbox[3]-y0],'dosya':f'katmanlar/{ad}','opaklik':l.opacity,'karisim':str(l.blend_mode).split('.')[-1]}
            if l.kind=='solidcolorfill': ent['not']='Gradient Overlay script ile yeniden çizildi (doğrusal, açı 0, ölçek %90; #A99C86 → #E8DFD6 → #A99C86); şekil maskesi PSD kaynaklı'
            if l.kind=='smartobject' and l.effects: ent['not']='Color Overlay efekti PSD içinde kapalı; ham raster kullanıldı'
            liste.append(ent)
            if l.kind=='type':
                runs,hiz,tr=run_props(l)
                fx=[{'tur':e.__class__.__name__,'acik':e.enabled} for e in l.effects] if l.effects else []
                olcum.append({'artboard':ab.name,'format':fmt,'katman':l.name,'grup':l.parent.name,
                  'bbox_artboard':ent['bbox_artboard'],'bbox_psd':list(l.bbox),'metin':l.text.replace('\r','\n'),
                  'fontset':[x['Name'] for x in l.resource_dict['FontSet']],'transform':tr,'hizalama':hiz,
                  'stil':runs,'efektler':fx,'efektler_acik':bool(l.effects.enabled) if l.effects else False})
        tuval_tum.save(f'{klas}/bilesik_urunsuz.png'); tuval_metinsiz.save(f'{klas}/bilesik_urunsuz_metinsiz.png')
        # Photoshop on izleme ile karsilastirma icin kirpim
        p.composite().crop(ab.bbox).convert('RGB').save(f'{klas}/psd_onizleme_urunlu.jpg',quality=88)
        katman_listesi[tag][fmt]={'artboard':ab.name,'boyut':[W,H],'bbox_psd':list(ab.bbox),'katmanlar':liste}
    json.dump({'kaynak':os.path.basename(f),'varyant':tag,'birim':'px (artboard koordinatı)','yazilar':olcum},open(f'{KOK}/{tag}/yazi_olcum_{tag}.json','w'),ensure_ascii=False,indent=1,default=_d)
json.dump(katman_listesi,open(f'{KOK}/katman_listesi.json','w'),ensure_ascii=False,indent=1,default=_d)
print('tamam')
