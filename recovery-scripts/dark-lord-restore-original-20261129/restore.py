from pathlib import Path
import os,sys,json,hashlib,tomllib
os.environ['BMS_RPG_PANEL_TOKEN']='REDACTED_SECRET';sys.path.insert(0,'work');import rpg_panel as p
W=Path('G:/CodexWork/dark-lord-restore-original-20261129');source='/plugins/ItemsAdder/contents/bms_metals/resourcepack/';report=json.loads((W/'pack-validation.json').read_text());main_server=p.SERVER;main_headers=p.HEADERS.copy()
for f in (W/'original-source').rglob('*'):
 if f.is_file():assert p.read(source+f.relative_to(W/'original-source').as_posix())==(W/'new-dark-lord-source'/f.relative_to(W/'original-source')).read_bytes(),'Concurrent armor asset update'
assert p.download('/plugins/ItemsAdder/output/generated.zip').content==(W/'backend-pack-before.zip').read_bytes(),'Backend pack changed; rebase required'
backup=W/'New-Dark-Lord-Armor-20261129.zip';p.upload_new('/plugins/Not Using',{backup.name:backup.read_bytes()});assert hashlib.sha256(p.download('/plugins/Not Using/'+backup.name).content).hexdigest()==hashlib.sha256(backup.read_bytes()).hexdigest();print('New Dark Lord Armor backup uploaded and byte-verified on server.',flush=True)
stage='original-dark-lord-'+report['backend']['sha1'][:12]+'.stage';p.upload_new('/plugins/ItemsAdder/output',{stage:(W/'backend-pack-restored.zip').read_bytes()});assert p.download('/plugins/ItemsAdder/output/'+stage).content==(W/'backend-pack-restored.zip').read_bytes()
# Deactivate only the new renderer. Native armor/cape and gameplay components remain active.
p.command('bmsreplica off')
for f in (W/'original-source').rglob('*'):
 if f.is_file():p.write(source+f.relative_to(W/'original-source').as_posix(),f.read_bytes())
p.call('PUT','/files/rename',json={'root':'/','files':[{'from':'plugins/BMSDarkLordReplica-1.0.2.jar','to':'plugins/Not Using/New-Dark-Lord-Armor-renderer-1.0.2-20261129.jar'}]})
p.call('PUT','/files/rename',json={'root':'/','files':[{'from':'plugins/ItemsAdder/output/generated.zip','to':'plugins/Not Using/New-Dark-Lord-Armor-generated-20261129.zip'}]})
p.call('PUT','/files/rename',json={'root':'/plugins/ItemsAdder/output','files':[{'from':stage,'to':'generated.zip'}]})
print('Original armor/cape sources and backend pack restored. New renderer inactive and moved to Not Using.',flush=True)
p.SERVER='https://gpanel.legionhosting.net/api/client/servers/00d2c719';p.HEADERS={'Authorization':'Bearer REDACTED_SECRET','Accept':'Application/vnd.pterodactyl.v1+json'}
folder='/plugins/forcepack';before=(W/'proxy-config-before.toml').read_bytes();assert p.read(folder+'/config.toml')==before,'Proxy changed; rebase required';cfg=tomllib.loads(before.decode());old=cfg['servers']['Working']['resourcepack']['urls'][0].removeprefix('forcepack://');assert p.download(folder+'/'+old).content==(W/'active-pack-before.zip').read_bytes()
sha=report['active']['sha1'];name='bms-working-original-dark-lord-'+sha[:12]+'.zip';p.upload_new(folder,{name:(W/'active-pack-restored.zip').read_bytes()});assert p.download(folder+'/'+name).content==(W/'active-pack-restored.zip').read_bytes()
p.write(folder+'/Not Using/New-Dark-Lord-Armor-proxy-before-restore-20261129.toml',before)
pack=cfg['servers']['Working']['resourcepack'];updated=before.replace(pack['urls'][0].encode(),('forcepack://'+name).encode()).replace(pack['hashes'][0].encode(),sha.encode());pack['urls']=['forcepack://'+name];pack['hashes']=[sha];assert tomllib.loads(updated.decode())==cfg;p.write(folder+'/config.toml',updated);p.command('vforcepack reload true')
result={'restored':'Original Dark Lord Armor V1, before texture detailing and jar recreation','backup_label':'New Dark Lord Armor','backup_pc':str(backup),'backup_server':'/plugins/Not Using/'+backup.name,'backup_sha256':hashlib.sha256(backup.read_bytes()).hexdigest(),'proxy_pack':name,'sha1':sha,'renderer_active':False,'backend_restarted':False,'proxy_restarted':False,'item_ids_stats_and_weapons_unchanged':True}
(W/'published.json').write_text(json.dumps(result,indent=2));print('Original Dark Lord pack published; ForcePack reloaded without restarting either server.',flush=True)
