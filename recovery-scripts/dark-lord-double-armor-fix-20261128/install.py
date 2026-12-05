import os,sys,json,hashlib,tomllib
from pathlib import Path
os.environ['BMS_RPG_PANEL_TOKEN']='REDACTED_SECRET';sys.path.insert(0,'work');import rpg_panel as p
W=Path('G:/CodexWork/dark-lord-double-armor-fix-20261128');report=json.loads((W/'pack-validation.json').read_text());source='/plugins/ItemsAdder/contents/bms_metals/resourcepack/'
assert p.download('/plugins/ItemsAdder/output/generated.zip').content==(W/'backend-pack-before.zip').read_bytes()
for f in (W/'before').rglob('*.json'):assert p.read(source+f.relative_to(W/'before').as_posix())==f.read_bytes()
f=W/'dark-lord-before-double-armor-fix.zip';p.upload_new('/plugins/Not Using',{f.name:f.read_bytes()});assert p.download('/plugins/Not Using/'+f.name).content==f.read_bytes()
stage='dark-lord-double-fix-'+report['backend']['sha1'][:12]+'.stage';p.upload_new('/plugins/ItemsAdder/output',{stage:(W/'backend-pack-updated.zip').read_bytes()});assert p.download('/plugins/ItemsAdder/output/'+stage).content==(W/'backend-pack-updated.zip').read_bytes()
for f in (W/'after').rglob('*.json'):p.write(source+f.relative_to(W/'after').as_posix(),f.read_bytes())
f=W/'BMSDarkLordReplica-1.0.2.jar';p.upload_new('/plugins',{f.name:f.read_bytes()});assert p.download('/plugins/'+f.name).content==f.read_bytes()
p.call('PUT','/files/rename',json={'root':'/','files':[{'from':'plugins/BMSDarkLordReplica-1.0.1.jar','to':'plugins/Not Using/BMSDarkLordReplica-before-double-fix-1.0.1.jar'},{'from':'plugins/ItemsAdder/output/generated.zip','to':'plugins/Not Using/generated-before-double-armor-fix.zip'},{'from':'plugins/ItemsAdder/output/'+stage,'to':'plugins/ItemsAdder/output/generated.zip'}]})
print('Backup, detail-only renderer and corrected backend pack installed and verified.',flush=True)
p.command('minecraft:save-all flush');p.command('minecraft:stop');print('Graceful backend restart requested.',flush=True)
# Upload and reload the corrected proxy pack while the backend restarts.
p.SERVER='https://gpanel.legionhosting.net/api/client/servers/00d2c719';p.HEADERS={'Authorization':'Bearer REDACTED_SECRET','Accept':'Application/vnd.pterodactyl.v1+json'}
folder='/plugins/forcepack';before=(W/'proxy-config-before.toml').read_bytes();assert p.read(folder+'/config.toml')==before;cfg=tomllib.loads(before.decode());old=cfg['servers']['Working']['resourcepack']['urls'][0].removeprefix('forcepack://');assert p.download(folder+'/'+old).content==(W/'active-pack-before.zip').read_bytes()
sha=report['active']['sha1'];name='bms-working-dark-lord-details-'+sha[:12]+'.zip';p.upload_new(folder,{name:(W/'active-pack-updated.zip').read_bytes()});assert p.download(folder+'/'+name).content==(W/'active-pack-updated.zip').read_bytes()
p.write(folder+'/Not Using/dark-lord-before-double-fix.toml',before);pack=cfg['servers']['Working']['resourcepack'];updated=before.replace(pack['urls'][0].encode(),('forcepack://'+name).encode()).replace(pack['hashes'][0].encode(),sha.encode());pack['urls']=['forcepack://'+name];pack['hashes']=[sha];assert tomllib.loads(updated.decode())==cfg;p.write(folder+'/config.toml',updated);p.command('vforcepack reload true')
(W/'published.json').write_text(json.dumps({'pack':name,'sha1':sha,'renderer':'1.0.2','full_body_display_parts':0,'raised_detail_parts':4,'owner_down_view_guard_degrees':25,'proxy_restarted':False,'original_and_detailed_backups_preserved':True},indent=2));print('ForcePack updated and reloaded without restarting the proxy.',flush=True)
