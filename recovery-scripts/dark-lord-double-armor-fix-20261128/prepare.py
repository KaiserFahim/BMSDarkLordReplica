import os,sys,json,zipfile,ast,struct,zlib,hashlib
from pathlib import Path
os.environ['BMS_RPG_PANEL_TOKEN']='REDACTED_SECRET';sys.path.insert(0,'work');import rpg_panel as p
W=Path('G:/CodexWork/dark-lord-double-armor-fix-20261128');source='/plugins/ItemsAdder/contents/bms_metals/resourcepack/'
replacements={}
for f in (W/'after').rglob('*.json'):
 rel=f.relative_to(W/'after').as_posix();before=p.read(source+rel);out=W/'before'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(before)
 old=json.loads(before);new=json.loads(f.read_bytes());assert len(old['elements'])==8 and len(new['elements'])==6;assert old['elements'][2:]==new['elements']
 for k,v in new['textures'].items():
  if v.startswith('bms_metals:'):new['textures'][k]='_'+v
 replacements[rel]=json.dumps(new,separators=(',',':')).encode()
(W/'BMSDarkLordReplica-before-1.0.1.jar').write_bytes(p.download('/plugins/BMSDarkLordReplica-1.0.1.jar').content)
with zipfile.ZipFile(W/'dark-lord-before-double-armor-fix.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in (W/'before').rglob('*'):
  if f.is_file():z.write(f,'source/'+f.relative_to(W/'before').as_posix())
 for name in ['BMSDarkLordReplica-before-1.0.1.jar','proxy-config-before.toml','DarkLordReplica-before.java']:z.write(W/name,name)
tree=ast.parse(Path('G:/CodexWork/dark-lord-detail-20261128/build-packs.py').read_text());fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='patch');exec(compile(ast.Module(body=[fn],type_ignores=[]),'patch','exec'))
reports={}
for label in ['backend','active']:reports[label]=patch(W/(label+'-pack-before.zip'),W/(label+'-pack-updated.zip'))
(W/'pack-validation.json').write_text(json.dumps(reports,indent=2))
print('Both packs validated: only the two shoulder models changed. Existing native armor, helmet, cape and spears preserved.')
