"""Sentinel-2 spectral change model. Real pixel analysis; NOT a trained neural net.
Input: 7-band GeoTIFFs, scaled surface reflectance + SCL. See MODEL_CARD.md.
"""
import hashlib, io, json, math, zipfile
from datetime import datetime
from pathlib import Path
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.warp import reproject, Resampling, transform_bounds, transform as project
from rasterio.features import shapes
from scipy import ndimage
from PIL import Image
def stamp(value):
    d=datetime.fromisoformat(value.replace('Z','+00:00'))
    if d.tzinfo is None:raise ValueError('Acquisition time must include timezone')
    return d.isoformat()
VERSION='resqnet-spectral-change-1.0'
BANDS=('blue','green','red','nir','swir16','swir22','scl')
PARAMS={'waterMNDWI':0.2,'baselineMNDWI':0.0,'waterChange':0.2,'waterMaxNDVI':0.3,
        'burnDNBR':0.27,'burnMinBaselineNDVI':0.3,'burnMinNDVIDrop':0.15,
        'minPixels':9,'minValidFraction':0.1,'maxDetections':25,'cloudBufferPixels':1}
MAX_PIXELS=768*768

def load_package(raw):
    if len(raw)>24_000_000:raise ValueError('Image package exceeds 24 MB')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names=z.namelist()
            if len(names)!=3 or set(names)!={'manifest.json','before.tif','after.tif'}:raise ValueError('ZIP must contain only manifest.json, before.tif and after.tif')
            if sum(i.file_size for i in z.infolist())>40_000_000:raise ValueError('Uncompressed package exceeds 40 MB')
            if z.getinfo('manifest.json').file_size>100_000:raise ValueError('Manifest too large')
            m=json.loads(z.read('manifest.json'))
            if m.get('schema')!='resqnet-s2-pair-v1' or m.get('bands')!=list(BANDS):raise ValueError('Unsupported manifest schema or band order')
            if m.get('units')!='surface_reflectance' or type(m.get('simulated')) is not bool:raise ValueError('Scaled surface_reflectance and explicit simulated boolean required')
            for key in ('before','after'):
                stamp(m[key]['observedAt'])
                if not isinstance(m[key].get('sceneId'),str) or len(m[key]['sceneId'])>200:raise ValueError('Scene ID required')
            if datetime.fromisoformat(stamp(m['before']['observedAt']))>=datetime.fromisoformat(stamp(m['after']['observedAt'])):raise ValueError('Before acquisition must precede after acquisition')
            if not isinstance(m.get('source'),str) or not m['source'].strip() or len(m['source'])>2000:raise ValueError('Source provenance required')
            before=read_raster(z.read('before.tif'));after=read_raster(z.read('after.tif'))
    except (zipfile.BadZipFile,KeyError,TypeError,json.JSONDecodeError) as e:raise ValueError('Invalid image package: '+str(e)) from e
    return m,before,after

def read_raster(raw):
    if raw[:4] not in (b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+'):raise ValueError('Only real GeoTIFF files accepted')
    with MemoryFile(raw) as mem,mem.open() as ds:
        epsg=ds.crs.to_epsg() if ds.crs else None
        if ds.driver!='GTiff' or ds.count!=7 or ds.width*ds.height>MAX_PIXELS or min(ds.width,ds.height)<3:raise ValueError('Expected 7-band GeoTIFF, 3..768 pixels per side and <=589824 pixels')
        if ds.width>768 or ds.height>768:raise ValueError('Image dimensions exceed 768 pixels')
        if epsg not in list(range(32646,32655))+list(range(32746,32755)):raise ValueError('Projected WGS84 UTM CRS required for Indonesia')
        t=ds.transform
        if t.b!=0 or t.d!=0 or not 10<=t.a<=60 or not -60<=t.e<=-10:raise ValueError('North-up 10..60 metre pixel grid required')
        bounds=transform_bounds(ds.crs,'EPSG:4326',*ds.bounds)
        if not (94<=bounds[0]<bounds[2]<=141.5 and -11.5<=bounds[1]<bounds[3]<=6.5):raise ValueError('Image outside Indonesia case-study bounds')
        if tuple(ds.descriptions)!=BANDS:raise ValueError('GeoTIFF band descriptions must match the manifest order')
        a=ds.read(masked=True).astype('float32').filled(np.nan)
        finite=a[:6][np.isfinite(a[:6])]
        if finite.size and (finite.min()<0 or finite.max()>1.5):raise ValueError('Reflectance must be scaled to 0..1.5; raw digital numbers are not accepted')
        scl=a[6][np.isfinite(a[6])]
        if scl.size and (np.any(scl!=np.floor(scl)) or scl.min()<0 or scl.max()>11):raise ValueError('SCL must contain integer classes 0..11')
        return {'pixels':a,'transform':t,'crs':ds.crs,'shape':(ds.height,ds.width),'bounds':bounds}

def aligned(before,after):
    if before['shape']==after['shape'] and before['transform']==after['transform'] and before['crs']==after['crs']:return before['pixels']
    result=np.full((7,*after['shape']),np.nan,dtype='float32')
    for k in range(7):
        reproject(before['pixels'][k],result[k],src_transform=before['transform'],src_crs=before['crs'],src_nodata=np.nan,
                  dst_transform=after['transform'],dst_crs=after['crs'],dst_nodata=np.nan,resampling=Resampling.nearest if k==6 else Resampling.bilinear)
    return result

def index(a,b):
    den=a+b
    return np.divide(a-b,den,out=np.full_like(den,np.nan),where=np.abs(den)>1e-6)

def infer(before,after):
    """Pure array inference; fixtures can exercise exactly the production model."""
    good=[]
    for x in (before,after):
        invalid=~np.isin(x[6],[4,5,6])|~np.all(np.isfinite(x[:6]),axis=0)
        good.append(~ndimage.binary_dilation(invalid,iterations=PARAMS['cloudBufferPixels']))
    bn=index(before[3],before[5]);an=index(after[3],after[5])
    bv=index(before[3],before[2]);av=index(after[3],after[2])
    bw=index(before[1],before[4]);aw=index(after[1],after[4])
    dnbr=bn-an
    valid=good[0]&good[1]&np.isfinite(bn)&np.isfinite(an)&np.isfinite(bv)&np.isfinite(av)&np.isfinite(bw)&np.isfinite(aw)
    flood=valid&(aw>PARAMS['waterMNDWI'])&(bw<PARAMS['baselineMNDWI'])&((aw-bw)>PARAMS['waterChange'])&(av<PARAMS['waterMaxNDVI'])
    burn=valid&(dnbr>PARAMS['burnDNBR'])&(bv>PARAMS['burnMinBaselineNDVI'])&((bv-av)>PARAMS['burnMinNDVIDrop'])&(aw<0)&~flood
    if valid.mean()<PARAMS['minValidFraction']:flood[:]=False;burn[:]=False
    mask=np.where(valid,0,255).astype('uint8');components=[]
    for category,test,code in [('flood',flood,1),('burn_scar',burn,2)]:
        labels,n=ndimage.label(test)
        counts=np.bincount(labels.ravel());keep=np.flatnonzero(counts>=PARAMS['minPixels']);keep=keep[keep!=0]
        lookup=np.zeros(len(counts),dtype=bool);lookup[keep]=True;mask[lookup[labels]]=code
        for k in keep:components.append((int(counts[k]),category,labels,int(k)))
    components.sort(key=lambda x:(-x[0],x[1],x[3]));total=len(components)
    regions=[(count,kind,labels==k) for count,kind,labels,k in components[:PARAMS['maxDetections']]]
    return {'mask':mask,'valid':valid,'dnbr':dnbr,'mndwi':aw,'ndvi':av,'components':regions,'totalRegions':total}

def rgb(a):
    x=np.moveaxis(a[[2,1,0]],0,-1)
    return (np.power(np.clip(np.nan_to_num(x)/0.3,0,1),1/1.4)*255).astype('uint8')

def analyze(raw,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    manifest,before,after=load_package(raw);b=aligned(before,after);a=after['pixels'];r=infer(b,a)
    fingerprint=hashlib.sha256(json.dumps({'model':VERSION,'parameters':PARAMS,'grid':list(after['transform']),'crs':after['crs'].to_string(),
        'before':{k:manifest['before'][k] for k in ('sceneId','observedAt')},'after':{k:manifest['after'][k] for k in ('sceneId','observedAt')}},sort_keys=True).encode())
    for pixels in (b,a):fingerprint.update(np.where(np.isfinite(pixels),pixels,np.nan).astype('<f4').tobytes())
    area=abs(after['transform'].a*after['transform'].e);features=[]
    for count,kind,region in r['components'][:PARAMS['maxDetections']]:
        yy,xx=np.where(region);pos=np.argmin((yy-yy.mean())**2+(xx-xx.mean())**2);row,col=int(yy[pos]),int(xx[pos])
        x,y=after['transform']*(col+.5,row+.5);lon,lat=project(after['crs'],'EPSG:4326',[x],[y])
        # Connected components are four-connected, as are polygon extraction defaults.
        geometry=next(g for g,v in shapes(region.astype('uint8'),mask=region,transform=after['transform']) if v==1)
        from rasterio.warp import transform_geom
        geometry=transform_geom(after['crs'],'EPSG:4326',geometry,precision=7)
        props={'id':len(features)+1,'category':kind,'areaHa':round(count*area/10000,4),'pixelCount':count,
               'lat':lat[0],'lon':lon[0],'meanDNBR':float(np.mean(r['dnbr'][region])),
               'meanMNDWI':float(np.mean(r['mndwi'][region])),'observedAt':stamp(manifest['after']['observedAt']),
               'verification':'unverified','interpretation':'Possible new inundation; seasonal water changes are possible' if kind=='flood' else 'Possible burn scar / vegetation disturbance; not evidence of an active fire'}
        features.append({'type':'Feature','geometry':geometry,'properties':props})
    valid=float(r['valid'].mean());total=r['totalRegions']
    result={'model':VERSION,'modelType':'deterministic spectral change detection (not a trained neural network)',
            'parameters':PARAMS,'analysisFingerprint':fingerprint.hexdigest(),'manifest':manifest,'inputSHA256':hashlib.sha256(raw).hexdigest(),
            'status':'insufficient_clear_pixels' if valid<PARAMS['minValidFraction'] else 'candidates_found' if total else 'no_candidates',
            'validFraction':valid,'excludedFraction':1-valid,'pixelAreaM2':area,'shape':list(after['shape']),
            'crs':after['crs'].to_string(),'bounds':list(after['bounds']),'totalCandidateRegions':total,
            'omittedRegions':max(0,total-PARAMS['maxDetections']),'detections':[f['properties'] for f in features],
            'limitations':['Candidate evidence, not confirmed emergencies or calibrated probabilities.',
             'Optical images cannot see through cloud; no candidates does not establish safety.',
             'Seasonal water, shadows, harvest and vegetation changes can mimic hazards.',
             'Burn scars are not active-fire detections. Acquisition time is not live event time.']}
    geo={'type':'FeatureCollection','features':features}
    from rasterio.warp import calculate_default_transform
    from rasterio.transform import array_bounds
    t,mw,mh=calculate_default_transform(after['crs'],'EPSG:4326',after['shape'][1],after['shape'][0],*array_bounds(*after['shape'],after['transform']))
    source_rgb=np.moveaxis(rgb(a),-1,0);mapped=np.zeros((3,mh,mw),dtype='uint8')
    for k in range(3):reproject(source_rgb[k],mapped[k],src_transform=after['transform'],src_crs=after['crs'],dst_transform=t,dst_crs='EPSG:4326',resampling=Resampling.bilinear)
    Image.fromarray(np.moveaxis(mapped,0,-1)).save(out/'map.png')
    result['mapBounds']=list(array_bounds(mh,mw,t))
    (out/'result.json').write_text(json.dumps(result,allow_nan=False,indent=2))
    (out/'detections.geojson').write_text(json.dumps(geo,allow_nan=False))
    Image.fromarray(rgb(b)).save(out/'before.png');Image.fromarray(rgb(a)).save(out/'after.png')
    overlay=rgb(a).astype('float32');colors={1:[0,170,255],2:[255,92,45],255:[120,120,130]}
    for code,color in colors.items():
        select=r['mask']==code;overlay[select]=.35*overlay[select]+.65*np.array(color)
    Image.fromarray(overlay.astype('uint8')).save(out/'overlay.png')
    profile={'driver':'GTiff','height':after['shape'][0],'width':after['shape'][1],'crs':after['crs'],'transform':after['transform'],'compress':'deflate'}
    with rasterio.open(out/'mask.tif','w',count=1,dtype='uint8',nodata=255,**profile) as ds:
        ds.write(r['mask'],1);ds.update_tags(model=VERSION,classes='0=no_candidate,1=new_water_candidate,2=burn_scar_candidate,255=excluded')
    with rasterio.open(out/'indices.tif','w',count=3,dtype='float32',nodata=float('nan'),**profile) as ds:
        for k,name in enumerate(('mndwi','dnbr','ndvi'),1):ds.write(np.where(r['valid'],r[name],np.nan).astype('float32'),k);ds.set_band_description(k,name)
    return result

def encode_pair(before,after,transform,crs,manifest):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json',json.dumps(manifest))
        for name,a in [('before',before),('after',after)]:
            with MemoryFile() as mem:
                with mem.open(driver='GTiff',height=a.shape[1],width=a.shape[2],count=7,dtype='float32',crs=crs,transform=transform,nodata=float('nan'),compress='deflate') as ds:
                    ds.write(a.astype('float32'))
                    for i,band in enumerate(BANDS,1):ds.set_band_description(i,band)
                z.writestr(name+'.tif',mem.read())
    return buf.getvalue()

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Analyse a Sentinel-2 before/after package independently of the dashboard.')
    parser.add_argument('package',type=Path,help='ZIP containing manifest.json, before.tif and after.tif')
    parser.add_argument('--output',type=Path,default=Path('runs/standalone'))
    args=parser.parse_args()
    result=analyze(args.package.read_bytes(),args.output)
    print(json.dumps({'status':result['status'],'regions':len(result['detections']),'output':str(args.output)},indent=2))
