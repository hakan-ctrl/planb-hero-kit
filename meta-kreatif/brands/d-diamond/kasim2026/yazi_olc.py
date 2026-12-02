import sys, json
from psd_tools import PSDImage
src,out,tema=sys.argv[1:4]
psd=PSDImage.open(src)
def _k(k):
    k=getattr(k,'value',k)
    if isinstance(k,bytes): k=k.decode('latin1')
    return str(k).strip("'")
def val(x):
    if hasattr(x,'items'): return {_k(k):val(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)) or (hasattr(x,'__iter__') and not isinstance(x,(str,bytes)) and not hasattr(x,'value')): return [val(v) for v in x]
    if hasattr(x,'enum') and hasattr(x,'typeID'): return _k(x.typeID)+'.'+_k(x.enum)
    if hasattr(x,'value'): x=x.value
    if isinstance(x,bytes):
        if all(32<=c<127 for c in x): return x.decode('ascii')
        try: return x.decode('utf-16-be').rstrip('\x00')
        except: return x.decode('latin1')
    if isinstance(x,str): return x.rstrip('\x00')
    if hasattr(x,'items') or isinstance(x,(list,tuple)): return val(x)
    try: json.dumps(x); return x
    except: return str(x)
def effects(l):
    r=[]
    for e in l.effects:
        d={'tur':type(e).__name__,'etkin':e.enabled}
        for k in ('blend_mode','opacity','color','size','distance','angle','choke','gradient','style','position','fill_type'):
            if hasattr(e,k):
                try: d[k]=val(getattr(e,k))
                except Exception as ex: pass
        r.append(d)
    return r
fontlar=set(); res=[]
for ab in psd:
    ax,ay=ab.bbox[:2]
    for l in ab.descendants():
        if l.kind!='type': continue
        ed=l.engine_dict; rd=l.resource_dict
        fs=[str(val(f['Name'])) for f in rd['FontSet']]
        fontlar.update(fs)
        tr=l.transform  # xx,xy,yx,yy,tx,ty
        sc=(tr[0]**2+tr[1]**2)**.5; scy=(tr[2]**2+tr[3]**2)**.5
        txt=ed['Editor']['Text'].value.rstrip('\r\x00')
        runs=[]; pos=0
        ra=ed['StyleRun']
        for ln,rn in zip(ra['RunLengthArray'],ra['RunArray']):
            s=rn['StyleSheet']['StyleSheetData']
            g=lambda k,d=None: val(s[k]) if k in s else d
            fc=g('FillColor'); renk=None
            if fc: v=fc['Values']; renk='#%02X%02X%02X'%tuple(round(c*255) for c in v[1:4])
            fsz=g('FontSize')
            runs.append({'metin':txt[pos:pos+int(ln)].replace('\r','\\n'),'font':fs[g('Font')] if g('Font') is not None else None,
              'punto_ham':fsz,'punto_etkin_px':round(fsz*scy,2) if fsz else None,'tracking':g('Tracking',0),
              'leading_ham':g('Leading'),'leading_etkin_px':round(g('Leading')*scy,2) if g('Leading') else None,'oto_leading':g('AutoLeading',True),
              'renk':renk,'alt_cizgi':g('Underline',False),'ustu_cizili':g('Strikethrough',False),'sahte_kalin':g('FauxBold',False),
              'harf':['normal','kucuk_buyuk','tumu_buyuk'][g('FontCaps',0)],'baseline_shift':g('BaselineShift',0),
              'yatay_olcek':g('HorizontalScale',1),'dikey_olcek':g('VerticalScale',1),'kerning_oto':g('AutoKerning',True)})
            pos+=int(ln)
        pr=ed['ParagraphRun']['RunArray'][0]['ParagraphSheet']['Properties']
        hiza=['sol','sag','orta','yasla_sol','yasla_sag','yasla_orta','yasla_tum'][int(val(pr['Justification'])) if 'Justification' in pr else 0]
        res.append({'tema':tema,'artboard':ab.name,'katman':l.name.strip(),'grup':l.parent.name,
          'bbox_artboard':[l.bbox[0]-ax,l.bbox[1]-ay,l.bbox[2]-ax,l.bbox[3]-ay],
          'metin':txt.replace('\r','\\n'),'satir_sayisi':len(txt.split('\r')),
          'transform':[round(t,5) for t in tr],'nokta_artboard':[round(tr[4]-ax,2),round(tr[5]-ay,2)],
          'olcek':round(scy,5),'fontset':fs,'hizalama':hiza,'opaklik':l.opacity,'karisim':str(l.blend_mode).split('.')[-1],
          'efektler':effects(l),'stil_parcalari':runs})
# alt çizgi / şerit gibi yazı dışı yardımcılar
diger=[]
for ab in psd:
    ax,ay=ab.bbox[:2]
    for l in ab.descendants():
        if l.kind in('type','group'): continue
        if l.parent.name.strip().upper()=='ÜRÜN': continue
        diger.append({'artboard':ab.name,'katman':l.name,'tur':l.kind,'grup':l.parent.name,'bbox_artboard':[l.bbox[0]-ax,l.bbox[1]-ay,l.bbox[2]-ax,l.bbox[3]-ay],'efektler':effects(l)})
json.dump({'kaynak':src.split('/')[-1],'tema':tema,'psd_fontlari':sorted(fontlar),'yazi_katmanlari':res,'diger_katman_efektleri':diger},open(out,'w'),ensure_ascii=False,indent=1,default=str)
print(tema,sorted(fontlar),len(res))
