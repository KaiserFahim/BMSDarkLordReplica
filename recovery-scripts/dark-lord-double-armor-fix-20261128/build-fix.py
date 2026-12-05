from pathlib import Path
import json
old=Path('G:/CodexWork/fantasy-dark-lord-replica-20261128');w=Path('G:/CodexWork/dark-lord-double-armor-fix-20261128')
source=(old/'src/net/bms/replica/DarkLordReplica.java').read_text();(w/'DarkLordReplica-before.java').write_text(source)
source=source.replace('        new Part("torso",EquipmentSlot.CHEST,0,24,0),\n','')
a=source.index('        new Part("right_cloth"');b=source.index('    static final Map<EquipmentSlot,String> IDS=')
source=source[:a]+'''        new Part("right_cloth",EquipmentSlot.CHEST,-2,12,3),new Part("left_cloth",EquipmentSlot.CHEST,2,12,4));
'''+source[b:]
source=source.replace('    record Gear(com.github.retrooper.packetevents.protocol.item.ItemStack real,com.github.retrooper.packetevents.protocol.item.ItemStack visual) {}\n','')
source='\n'.join(line for line in source.split('\n') if not line.startswith('import com.github.retrooper') and not line.startswith('import io.github.retrooper') and 'final Map<Integer,Map<com.github.' not in line)
source=source.replace('    PacketListenerAbstract packetListener; long tick; long packets; boolean enabled=true;','    long tick; boolean enabled=true;')
a=source.index('            packetListener=');b=source.index('            getServer().getPluginManager().registerEvents',a);source=source[:a]+source[b:]
source=source.replace('Dark Lord jar geometry enabled: 9 independently posed parts, shared cape transport, packet-only native armor masking.','Dark Lord detail renderer enabled: native armor base, 4 raised detail parts; no equipment packet replacements.')
a=source.index('    ItemStack hidden(');b=source.index('    ItemDisplay spawn(',a)
source=source[:a]+'''    void refreshGear(Player p,Wearer w,Map<EquipmentSlot,ItemStack> gear){w.gear=Map.copyOf(gear);}
'''+source[b:]
source=source.replace('            // Create geometry before enabling the transparent world equipment copy.','            // Native armor renders the complete base; attach only shoulders and cloth, never a second full suit.')
source=source.replace('copies.remove(p.getEntityId());','').replace('copies.clear();if(packetListener!=null)PacketEvents.getAPI().getEventManager().unregisterListener(packetListener);','')
a=source.index('                var visual=hidden(item);');b=source.index('            }\n            for(Player p:',a)
source=source[:a]+'''                if(!matches(item,s)||!Arrays.equals(before,item.serializeAsBytes()))throw new IllegalStateException("Item identity invariant failed: "+s);
                var vanilla=new ItemStack(item.getType());if(matches(vanilla,s))throw new IllegalStateException("Vanilla item matched custom armor");passed++;
'''+source[b:]
source=source.replace('clone/component/transform checks','identity/native-armor/transform checks')
a=source.index('        sender.sendMessage("Dark Lord replica 1.0.1:');b=source.index('\n        for(var e:wearers.entrySet())',a)
source=source[:a]+'''        sender.sendMessage("Dark Lord replica 1.0.2: enabled="+enabled+", detail pieces="+wearers.values().stream().mapToInt(w->w.pieces.size()).sum()+". Native armor base; no duplicate body/limb shells and no equipment packet replacements. Owner down-view guard enabled.");'''+source[b:]
source=source.replace('boolean show=v.getWorld()==p.getWorld()','boolean show=!(v.equals(p)&&p.getLocation().getPitch()>25)&&v.getWorld()==p.getWorld()')
# Check visibility every tick for the camera-pitch guard; the transport already skips unchanged viewer sets.
source=source.replace('if(tick%5==0||!w.viewers.containsKey(part)){','if(true){')
assert 'copies.' not in source and 'PacketEvents' not in source and 'hidden(' not in source
source=source.replace('/** Only world-render copies are changed. Inventories, durability and attributes are untouched. */','/** Native armor base with raised shoulder/cloth details only. No inventory or equipment packet changes. */')
out=w/'src/net/bms/replica/DarkLordReplica.java';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(source)
(w/'plugin.yml').write_text((old/'plugin.yml').read_text().replace('version: 1.0.1','version: 1.0.2').replace('Fantasy Armor Dark Lord per-limb server resource-pack conversion.','Dark Lord native armor with raised shoulder and cloth details.'))
for side in ['right','left']:
 rel='assets/bms_metals/models/item/dark_lord_replica_'+side+'_arm.json';original=json.loads((old/'staged'/rel).read_text());assert len(original['elements'])==8
 modified={**original,'elements':original['elements'][2:]};assert len(modified['elements'])==6
 out=w/'after'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(modified,separators=(',',':')))
print('Detail-only renderer: 4 attachments; each shoulder has 6 raised-detail cuboids; native body remains sole armor shell.')
