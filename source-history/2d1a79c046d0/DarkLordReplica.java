package net.bms.replica;

import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.joml.Matrix4f;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.lang.reflect.*;
import com.github.retrooper.packetevents.PacketEvents;
import com.github.retrooper.packetevents.event.*;
import com.github.retrooper.packetevents.protocol.packettype.PacketType;
import com.github.retrooper.packetevents.protocol.player.Equipment;
import com.github.retrooper.packetevents.wrapper.play.server.WrapperPlayServerEntityEquipment;
import io.github.retrooper.packetevents.util.SpigotConversionUtil;

/** Only world-render copies are changed. Inventories, durability and attributes are untouched. */
public final class DarkLordReplica extends JavaPlugin implements Listener {
    record Part(String name, EquipmentSlot slot, float x,float y, int limb) {}
    static final List<Part> PARTS=List.of(
        new Part("torso",EquipmentSlot.CHEST,0,24,0),
        new Part("right_arm",EquipmentSlot.CHEST,-5,22,1),new Part("left_arm",EquipmentSlot.CHEST,5,22,2),
        new Part("right_cloth",EquipmentSlot.CHEST,-2,12,3),new Part("left_cloth",EquipmentSlot.CHEST,2,12,4),
        new Part("right_leg",EquipmentSlot.LEGS,-2,12,3),new Part("left_leg",EquipmentSlot.LEGS,2,12,4),
        new Part("right_boot",EquipmentSlot.FEET,-2,12,3),new Part("left_boot",EquipmentSlot.FEET,2,12,4));
    static final NamespacedKey HIDDEN=new NamespacedKey("bms_metals","dark_lord_replica_hidden");
    static final Map<EquipmentSlot,String> IDS=Map.of(EquipmentSlot.CHEST,"dark_metal_chestplate",EquipmentSlot.LEGS,"dark_metal_leggings",EquipmentSlot.FEET,"dark_metal_boots");
    record Gear(com.github.retrooper.packetevents.protocol.item.ItemStack real,com.github.retrooper.packetevents.protocol.item.ItemStack visual) {}
    static final class Wearer {
        final Map<Part,ItemDisplay> pieces=new HashMap<>(); final Map<Part,Set<UUID>> viewers=new HashMap<>();
        Location last; float phase, speed; long swing=-100; Map<EquipmentSlot,ItemStack> gear=Map.of();
    }
    final Map<UUID,Wearer> wearers=new HashMap<>();
    final Map<Integer,Map<com.github.retrooper.packetevents.protocol.player.EquipmentSlot,Gear>> copies=new ConcurrentHashMap<>();
    Object attachments,capePlugin; Method prepare,update,detach,bodyYaw;
    PacketListenerAbstract packetListener; long tick; long packets; boolean enabled=true;
    public void onEnable() {
        try {
            var cape=getServer().getPluginManager().getPlugin("BMSCapes");capePlugin=cape;
            bodyYaw=cape.getClass().getDeclaredMethod("yaw",Player.class);bodyYaw.setAccessible(true);
            var field=cape.getClass().getDeclaredField("attachments");field.setAccessible(true);attachments=field.get(cape);
            if(attachments==null)throw new IllegalStateException("BMSCapes attachment transport is unavailable");
            var type=attachments.getClass();prepare=type.getMethod("prepare",Player.class,int.class);update=type.getMethod("update",Player.class,int.class,Set.class);detach=type.getMethod("detachDisplay",UUID.class,int.class);
            packetListener=new PacketListenerAbstract(PacketListenerPriority.HIGHEST) {
                @Override public void onPacketSend(PacketSendEvent e) {
                    if(e.getPacketType()!=PacketType.Play.Server.ENTITY_EQUIPMENT)return;
                    var wrapper=new WrapperPlayServerEntityEquipment(e);
                    // Local-player equipment packets also update its client inventory. Keep that copy native.
                    if(e.getUser().getEntityId()==wrapper.getEntityId())return;
                    var map=copies.get(wrapper.getEntityId());if(map==null)return;
                    List<Equipment> out=new ArrayList<>();boolean changed=false;
                    for(var item:wrapper.getEquipment()) {var g=map.get(item.getSlot());if(g!=null&&g.real.equals(item.getItem())){out.add(new Equipment(item.getSlot(),g.visual));changed=true;}else out.add(item);}
                    if(changed){wrapper.setEquipment(out);e.markForReEncode(true);packets++;}
                }
            };
            PacketEvents.getAPI().getEventManager().registerListener(packetListener);
            getServer().getPluginManager().registerEvents(this,this);
            getServer().getScheduler().runTaskTimer(this,()->{try{step();}catch(Throwable e){getLogger().log(java.util.logging.Level.SEVERE,"Replica stopped; restoring native armor rendering",e);getServer().getPluginManager().disablePlugin(this);}},1,1);
            getLogger().info("Dark Lord jar geometry enabled: 9 independently posed parts, shared cape transport, packet-only native armor masking.");
        } catch(Exception e){getLogger().log(java.util.logging.Level.SEVERE,"Unable to start replica safely",e);getServer().getPluginManager().disablePlugin(this);}
    }
    static boolean matches(ItemStack i,EquipmentSlot slot) {
        if(i==null||i.getType().isAir()||!i.hasItemMeta())return false;
        var model=i.getItemMeta().getItemModel();return model!=null&&model.equals(new NamespacedKey("bms_metals",IDS.get(slot)));
    }
    static boolean renderable(Player p){return p.isOnline()&&!p.isDead()&&!p.isInvisible()&&p.getGameMode()!=GameMode.SPECTATOR&&p.getPose()!=Pose.SLEEPING;}
    ItemStack hidden(ItemStack actual){var c=actual.clone();var m=c.getItemMeta();var eq=m.getEquippable();eq.setModel(HIDDEN);m.setEquippable(eq);c.setItemMeta(m);return c;}
    static com.github.retrooper.packetevents.protocol.player.EquipmentSlot peSlot(EquipmentSlot s){return switch(s){case CHEST->com.github.retrooper.packetevents.protocol.player.EquipmentSlot.CHEST_PLATE;case LEGS->com.github.retrooper.packetevents.protocol.player.EquipmentSlot.LEGGINGS;case FEET->com.github.retrooper.packetevents.protocol.player.EquipmentSlot.BOOTS;default->throw new IllegalArgumentException();};}
    void refreshGear(Player p,Wearer w,Map<EquipmentSlot,ItemStack> gear){
        if(gear.equals(w.gear))return;
        var cache=new HashMap<com.github.retrooper.packetevents.protocol.player.EquipmentSlot,Gear>();
        for(var e:gear.entrySet())cache.put(peSlot(e.getKey()),new Gear(SpigotConversionUtil.fromBukkitItemStack(e.getValue()),SpigotConversionUtil.fromBukkitItemStack(hidden(e.getValue()))));
        if(cache.isEmpty())copies.remove(p.getEntityId());else copies.put(p.getEntityId(),Map.copyOf(cache));
        Set<EquipmentSlot> changed=new HashSet<>(w.gear.keySet());changed.addAll(gear.keySet());w.gear=Map.copyOf(gear);
        // Send the same normal equipment packet through the filter to refresh already-visible wearers.
        List<Equipment> eq=new ArrayList<>();for(var s:changed)eq.add(new Equipment(peSlot(s),SpigotConversionUtil.fromBukkitItemStack(p.getEquipment().getItem(s))));
        for(Player viewer:getServer().getOnlinePlayers())if(!viewer.equals(p)&&viewer.getWorld()==p.getWorld()&&viewer.canSee(p))PacketEvents.getAPI().getPlayerManager().sendPacket(viewer,new WrapperPlayServerEntityEquipment(p.getEntityId(),eq));
    }
    ItemDisplay spawn(Player p,Part part){
        Location l=p.getLocation().add(0,p.getHeight(),0);l.setYaw(0);l.setPitch(0);
        ItemStack item=new ItemStack(Material.PAPER);item.editMeta(m->m.setItemModel(new NamespacedKey("bms_metals","dark_lord_replica_"+part.name)));
        var d=p.getWorld().spawn(l,ItemDisplay.class,e->{e.setVisibleByDefault(false);e.setPersistent(false);e.setGravity(false);e.setNoPhysics(true);e.setInvulnerable(true);e.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);e.setItemStack(item);e.setViewRange(.75f);e.setDisplayWidth(3);e.setDisplayHeight(4);e.setShadowRadius(0);e.setInterpolationDelay(0);e.setInterpolationDuration(1);e.addScoreboardTag("bms_dark_lord_replica");});
        try{prepare.invoke(attachments,p,d.getEntityId());}catch(Exception e){d.remove();throw new IllegalStateException(e);}return d;
    }
    void remove(Player p,Wearer w,Part part){var d=w.pieces.remove(part);w.viewers.remove(part);if(d!=null){try{detach.invoke(attachments,p.getUniqueId(),d.getEntityId());}catch(Exception e){getLogger().warning(e.toString());}d.remove();}}
    Matrix4f pose(Player p,Wearer w,Part part){
        float scale=.9375f, crouch=p.isSneaking()?1:0;
        float degrees=p.getLocation().getYaw();try{degrees=(Float)bodyYaw.invoke(capePlugin,p);}catch(Exception ignored){}
        float yaw=(float)Math.toRadians(degrees);
        Matrix4f base=new Matrix4f().translation(0,.001f*scale-(float)p.getHeight(),0).rotateY(-yaw).scale(scale);
        // Swimming, crawling and elytra use a prone body rather than keeping upright armor.
        if(p.isSwimming()||p.isGliding()||p.getPose()==Pose.SWIMMING)base.translate(0,.35f,.1f).rotateX((float)Math.toRadians(90+p.getLocation().getPitch()));
        base.translate(0,-crouch*3.2f/16,0);
        float y=part.y, z=0,angle=0;
        if(part.limb==0){base.translate(0,24f/16,0).rotateX(crouch*.5f);}
        else {
            if(crouch>0){if(part.limb<=2){y-=2;z=-1;}else{y-=1;z=-4;}}
            base.translate(part.x/16,y/16,z/16);
            float walk=(float)Math.cos(w.phase*.6662f)*w.speed;
            angle=switch(part.limb){case 1->-walk;case 2->walk;case 3->walk*1.4f;case 4->-walk*1.4f;default->0;};
            if(part.limb<=2){angle+=crouch*.4f;boolean right=part.limb==1;var held=right?p.getInventory().getItemInMainHand():p.getInventory().getItemInOffHand();if(!held.getType().isAir())angle=angle*.5f-.314f;
                if(p.isHandRaised()&&((p.getActiveItemHand()==EquipmentSlot.HAND)==right))angle=-1.1f-(float)Math.toRadians(p.getLocation().getPitch())*.4f;
                long elapsed=tick-w.swing;if(right&&elapsed>=0&&elapsed<6)angle-=(float)Math.sin(Math.sqrt(elapsed/6.0)*Math.PI)*1.2f;
                base.rotateZ((right?-1:1)*((float)Math.cos(tick*.09f)*.05f+.05f));
            }
            base.rotateX(angle);
        }
        // Counter the fixed 180-degree turn in the native ItemDisplay renderer; model origin is its center.
        return base.rotateY((float)Math.PI);
    }
    void step(){
        tick++;
        for(Player p:getServer().getOnlinePlayers()){
            Wearer w=wearers.computeIfAbsent(p.getUniqueId(),k->new Wearer());
            if(w.last!=null&&w.last.getWorld()!=p.getWorld()){for(var part:List.copyOf(w.pieces.keySet()))remove(p,w,part);w.last=null;}
            var gear=new EnumMap<EquipmentSlot,ItemStack>(EquipmentSlot.class);
            if(enabled&&renderable(p))for(var s:IDS.keySet()){var item=p.getEquipment().getItem(s);if(matches(item,s))gear.put(s,item.clone());}
            // Create geometry before enabling the transparent world equipment copy.
            for(var part:PARTS){if(!gear.containsKey(part.slot)){remove(p,w,part);continue;}var d=w.pieces.computeIfAbsent(part,k->spawn(p,part));if(!d.isValid()){remove(p,w,part);continue;}
                Location loc=p.getLocation().add(0,p.getHeight(),0);loc.setYaw(0);loc.setPitch(0);d.teleport(loc);
                d.setInterpolationDelay(0);d.setTransformationMatrix(pose(p,w,part));
                if(tick%5==0||!w.viewers.containsKey(part)){
                    Set<UUID> viewers=new HashSet<>();for(Player v:getServer().getOnlinePlayers()){boolean show=v.getWorld()==p.getWorld()&&v.canSee(p)&&v.getLocation().distanceSquared(p.getLocation())<48*48;if(show){viewers.add(v.getUniqueId());if(!w.viewers.getOrDefault(part,Set.of()).contains(v.getUniqueId()))v.showEntity(this,d);}else if(w.viewers.getOrDefault(part,Set.of()).contains(v.getUniqueId()))v.hideEntity(this,d);}
                    try{update.invoke(attachments,p,d.getEntityId(),viewers);}catch(Exception e){throw new IllegalStateException(e);}w.viewers.put(part,Set.copyOf(viewers));
                }
            }
            refreshGear(p,w,gear);
            var here=p.getLocation();float distance=w.last==null?0:(float)Math.hypot(here.getX()-w.last.getX(),here.getZ()-w.last.getZ());if(distance>1)distance=0;w.speed+=(Math.min(1,distance*4)-w.speed)*.4f;w.phase+=w.speed;w.last=here;
        }
    }
    @EventHandler public void swing(PlayerAnimationEvent e){var w=wearers.get(e.getPlayer().getUniqueId());if(w!=null)w.swing=tick;}
    @EventHandler public void quit(PlayerQuitEvent e){var p=e.getPlayer();var w=wearers.remove(p.getUniqueId());if(w!=null)for(var part:List.copyOf(w.pieces.keySet()))remove(p,w,part);copies.remove(p.getEntityId());}
    public void onDisable(){enabled=false;for(var p:getServer().getOnlinePlayers()){var w=wearers.remove(p.getUniqueId());if(w!=null){for(var part:List.copyOf(w.pieces.keySet()))remove(p,w,part);refreshGear(p,w,Map.of());}}copies.clear();if(packetListener!=null)PacketEvents.getAPI().getEventManager().unregisterListener(packetListener);}
    public boolean onCommand(CommandSender sender,Command command,String label,String[] args){
        if(!sender.hasPermission("bms.replica.admin")){sender.sendMessage("No permission.");return true;}
        if(args.length>0&&args[0].equalsIgnoreCase("selftest")){
            int passed=0;
            for(var s:IDS.keySet()){
                var item=new ItemStack(s==EquipmentSlot.CHEST?Material.NETHERITE_CHESTPLATE:s==EquipmentSlot.LEGS?Material.NETHERITE_LEGGINGS:Material.NETHERITE_BOOTS);
                item.editMeta(m->m.setItemModel(new NamespacedKey("bms_metals",IDS.get(s))));var before=item.serializeAsBytes();
                var visual=hidden(item);if(!Arrays.equals(before,item.serializeAsBytes())||!matches(item,s)||!HIDDEN.equals(visual.getItemMeta().getEquippable().getModel()))throw new IllegalStateException("Clone invariant failed: "+s);
                var roundtrip=SpigotConversionUtil.toBukkitItemStack(SpigotConversionUtil.fromBukkitItemStack(visual));if(!HIDDEN.equals(roundtrip.getItemMeta().getEquippable().getModel()))throw new IllegalStateException("Packet component roundtrip failed: "+s);passed++;
            }
            for(Player p:getServer().getOnlinePlayers())for(var part:PARTS){var m=pose(p,new Wearer(),part);float[] matrix=new float[16];m.get(matrix);for(float f:matrix)if(!Float.isFinite(f))throw new IllegalStateException("Nonfinite transform");passed++;}
            sender.sendMessage("Replica selftest PASS: "+passed+" clone/component/transform checks. Existing player inventories untouched.");
        }
        if(args.length>0&&args[0].equalsIgnoreCase("off"))enabled=false;
        if(args.length>0&&args[0].equalsIgnoreCase("on"))enabled=true;
        sender.sendMessage("Dark Lord replica 1.0.1: enabled="+enabled+", pieces="+wearers.values().stream().mapToInt(w->w.pieces.size()).sum()+", masked wearers="+copies.size()+", equipment packets="+packets+". Owner inventory guard enabled; no inventories modified.");
        for(var e:wearers.entrySet())if(!e.getValue().pieces.isEmpty())sender.sendMessage(e.getKey()+": "+e.getValue().pieces.keySet());return true;
    }
}
