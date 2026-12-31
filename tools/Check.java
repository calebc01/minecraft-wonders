// Developer tool, run by loadcheck.py: reads region files with the game's own code and reports anything it dislikes.
import java.io.*; import java.nio.file.*; import java.util.*;
import net.minecraft.*; import net.minecraft.core.*; import net.minecraft.core.registries.*; import net.minecraft.nbt.*; import net.minecraft.resources.*;
import net.minecraft.server.Bootstrap; import net.minecraft.world.level.*; import net.minecraft.world.level.biome.Biome; import net.minecraft.world.level.block.*; import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.BlockState; import net.minecraft.world.level.chunk.*; import net.minecraft.world.level.chunk.storage.*; import net.minecraft.data.registries.VanillaRegistries;
import com.mojang.serialization.Lifecycle;
public class Check {
  static Map<String,Integer> errs=new TreeMap<>(), seen=new TreeMap<>(); static void err(String s){ errs.merge(s,1,Integer::sum); }
  public static void main(String[] a) throws Exception {
    SharedConstants.tryDetectVersion(); Bootstrap.bootStrap();
    PrintStream out=System.out;
    HolderLookup.Provider look=VanillaRegistries.createWorldLookup();
    BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(look).forEach(q->q.apply());
    MappedRegistry<Biome> br=new MappedRegistry<>(Registries.BIOME, Lifecycle.stable());
    look.lookupOrThrow(Registries.BIOME).listElements().forEach(h->br.register(h.key(),h.value(),RegistrationInfo.BUILT_IN)); br.freeze();
    PalettedContainerFactory f=PalettedContainerFactory.create((Registry<Biome>)br);
    LevelHeightAccessor lh=LevelHeightAccessor.create(-64,384);
    int chunks=0,full=0,bes=0,items=0,books=0,loot=0; 
    for(String name: a){ File file=new File(name); if(!file.getName().endsWith(".mca")) continue;
      byte[] d=Files.readAllBytes(file.toPath()); if(d.length<8192) continue; java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(d);
      for(int i=0;i<1024;i++){ int loc=b.getInt(i*4); if(loc==0) continue; int off=(loc>>>8)*4096; int len=b.getInt(off);
        CompoundTag t; try{ t=NbtIo.read(new DataInputStream(new BufferedInputStream(new java.util.zip.InflaterInputStream(new ByteArrayInputStream(d,off+5,len-1))))); }catch(Exception e){err("nbt "+e);continue;}
        chunks++; int dv=t.getIntOr("DataVersion",0), now=SharedConstants.getCurrentVersion().dataVersion().version(); if(dv<now) try{ String was=t.getStringOr("Status",t.getStringOr("status","")); t=net.minecraft.util.datafix.DataFixTypes.CHUNK.updateToCurrentVersion(net.minecraft.util.datafix.DataFixers.getDataFixer(),t,dv); t.putString("status",was); /* the last fix marks old chunks for retrogen, which would skip them here */ }catch(Throwable e){err("fix "+e);continue;} SerializableChunkData c; try{ c=SerializableChunkData.parse(lh,f,t);}catch(Throwable e){err("parse "+e);continue;}
        if(c==null){err("null chunk");continue;} if(!c.chunkStatus().toString().contains("full")){ seen.merge(c.chunkStatus()+" from "+t.get("Status"),1,Integer::sum); continue; } full++;
        Map<Integer,LevelChunkSection> sec=new HashMap<>(); for(var s:c.sectionData()) if(s.chunkSection()!=null) sec.put(s.y(),s.chunkSection());
        if(sec.size()!=24) err("sections "+sec.size());
        Set<BlockPos> have=new HashSet<>();
        for(CompoundTag e:c.blockEntities()){ bes++; int x=e.getIntOr("x",0),y=e.getIntOr("y",0),z=e.getIntOr("z",0); BlockPos p=new BlockPos(x,y,z); have.add(p);
          if((x>>4)!=c.chunkPos().x()||(z>>4)!=c.chunkPos().z()) err("be outside chunk");
          BlockState st=sec.get(y>>4).getBlockState(x&15,y&15,z&15); BlockEntity be; try{ be=BlockEntity.loadStatic(p,st,e,look);}catch(Throwable q){err("be "+q);continue;}
          if(be==null){err("be null "+e.getStringOr("id","?")+" on "+st);continue;} if(!be.isValidBlockState(st)) err("be/state mismatch "+e.getStringOr("id","?")+" "+st);
          CompoundTag back=be.saveWithFullMetadata(look);
          for(String k:new String[]{"Items","Book","LootTable","SpawnData"}) if(e.contains(k)){ Tag o=e.get(k),n=back.get(k); if(k.equals("SpawnData")?n==null:!Objects.equals(o,n)) err("lost/changed "+k+" in "+e.getStringOr("id","?")+(errs.size()<6?"\n   wrote "+o+"\n   read  "+n:""));
             if(k.equals("Items")) items+=((ListTag)o).size(); if(k.equals("Book")) books++; if(k.equals("LootTable")) loot++; } }
        for(var s:sec.entrySet()) if(s.getValue().maybeHas(q->q.hasBlockEntity())) for(int x=0;x<16;x++)for(int y=0;y<16;y++)for(int z=0;z<16;z++){ BlockState st=s.getValue().getBlockState(x,y,z);
          if(st.hasBlockEntity()&&!have.contains(new BlockPos(c.chunkPos().getMinBlockX()+x,s.getKey()*16+y,c.chunkPos().getMinBlockZ()+z))) err("missing block entity for "+st.getBlock()); }
      } }
    out.println("chunks "+chunks+" full "+full+" blockEntities "+bes+" fixedItems "+items+" lecternBooks "+books+" lootTables "+loot); System.err.println("chunks "+chunks+" full "+full+" blockEntities "+bes+" fixedItems "+items+" lecternBooks "+books+" lootTables "+loot);
    if(!seen.isEmpty()) System.err.println("unfinished "+seen); if(full==0) err("no finished chunks were read, so nothing was checked");
    System.err.println(errs.isEmpty()?"NO PROBLEMS":""); errs.forEach((k,v)->System.err.println(v+" x "+k)); System.exit(0);
  } }