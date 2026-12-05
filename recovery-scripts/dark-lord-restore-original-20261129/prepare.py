from pathlib import Path
import os,sys,json,zipfile,hashlib,tomllib,concurrent.futures,ast,struct,zlib
os.environ['BMS_RPG_PANEL_TOKEN']='REDACTED_SECRET';sys.path.insert(0,'work');import rpg_panel as p
W=Path('G:/CodexWork/dark-lord-restore-original-20261129');old=Path('G:/CodexWork/fantasy-dark-lord-replica-20261128');fix=Path('G:/CodexWork/dark-lord-double-armor-fix-20261128')
original=Path('G:/CodexWork/dark-lord-detail-20261128/dark-lord-original-20261128.zip');assert hashlib.sha256(original.read_bytes()).hexdigest()=='0ba2f26adc1a63a2325e67e8d56b3fae94e6cb5c935f4655cda51e6a83bf306e'
source='/plugins/ItemsAdder/contents/bms_metals/resourcepack/';restores={}
with zipfile.ZipFile(original) as z:
 for n in z.namelist():
  if n.startswith('source/assets/bms_metals/textures/') or n in ['source/assets/bms_metals/models/item/dark_metal_helmet.json','source/assets/bms_metals/models/item/dark_lord_cape.json']:restores[n.removeprefix('source/')]=z.read(n)
assert len(restores)==10
all_paths=set(restores)
for m in json.loads((old/'release-manifest.json').read_text()):
 if 'spear' not in m['source']:all_paths.add('assets/bms_metals/'+m['source'])
def get(rel):return rel,p.read(source+rel)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for rel,data in pool.map(get,sorted(all_paths)):
  f=W/'new-dark-lord-source'/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
for name in ['armor','capes','equipment']:(W/(name+'-current.yml')).write_bytes(p.read('/plugins/ItemsAdder/contents/bms_metals/configs/'+name+'.yml'))
jar='BMSDarkLordReplica-1.0.2.jar';(W/jar).write_bytes(p.download('/plugins/'+jar).content)
(W/'backend-pack-before.zip').write_bytes(p.download('/plugins/ItemsAdder/output/generated.zip').content)
p.SERVER='https://gpanel.legionhosting.net/api/client/servers/00d2c719';p.HEADERS={'Authorization':'Bearer REDACTED_SECRET','Accept':'Application/vnd.pterodactyl.v1+json'}
config=p.read('/plugins/forcepack/config.toml');(W/'proxy-config-before.toml').write_bytes(config);cfg=tomllib.loads(config.decode());name=cfg['servers']['Working']['resourcepack']['urls'][0].removeprefix('forcepack://');(W/'active-pack-before.zip').write_bytes(p.download('/plugins/forcepack/'+name).content)
manifest={'name':'New Dark Lord Armor','version':'Native armor with mod-derived raised shoulders and cloth, renderer 1.0.2','source_root':source,'renderer':jar,'source_files':sorted(all_paths),'active_proxy_pack':name,'restore_note':'Restore this source tree, install the included renderer JAR, then rebuild/publish the resource pack. Existing item IDs and stats remain unchanged.'}
(W/'new-dark-lord-manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(W/'New-Dark-Lord-Armor-20261129.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in (W/'new-dark-lord-source').rglob('*'):
  if f.is_file():z.write(f,'source/'+f.relative_to(W/'new-dark-lord-source').as_posix())
 for f in [W/jar,W/'backend-pack-before.zip',W/'active-pack-before.zip',W/'proxy-config-before.toml',W/'new-dark-lord-manifest.json',*W.glob('*-current.yml')]:z.write(f,f.name)
 z.write(fix/'src/net/bms/replica/DarkLordReplica.java','renderer-source/net/bms/replica/DarkLordReplica.java');z.write(fix/'plugin.yml','renderer-source/plugin.yml')
replacements={}
for rel,data in restores.items():
 out=W/'original-source'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
 compiled=rel
 if '/textures/armor/' in rel:compiled='assets/bms_metals/textures/entity/equipment/'+('humanoid_leggings' if 'layer_2' in rel else 'humanoid')+'/dark_metal.png'
 if '/models/' in rel:
  obj=json.loads(data)
  for k,v in obj.get('textures',{}).items():
   if v.startswith('bms_metals:'):obj['textures'][k]='_'+v
  data=json.dumps(obj,separators=(',',':')).encode()
 replacements[compiled]=data
tree=ast.parse(Path('G:/CodexWork/dark-lord-detail-20261128/build-packs.py').read_text());fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='patch');exec(compile(ast.Module(body=[fn],type_ignores=[]),'patch','exec'))
all_replacements=replacements;report={}
for label in ['backend','active']:
 with zipfile.ZipFile(W/(label+'-pack-before.zip')) as z:replacements={n:d for n,d in all_replacements.items() if z.read(n)!=d}
 report[label]=patch(W/(label+'-pack-before.zip'),W/(label+'-pack-restored.zip'))
(W/'pack-validation.json').write_text(json.dumps(report,indent=2));print('New Dark Lord Armor backed up locally with sources, renderer and both current packs. Original V1 assets verified and restoration packs prepared.',flush=True)
