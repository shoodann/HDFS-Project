import java.io.*;
import java.util.*;
import java.nio.file.Files;
import org.apache.hadoop.fs.*;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.hdfs.DFSInputStream;
import org.apache.hadoop.hdfs.protocol.*;
public class Trial {
 public static void main(String[] args)throws Exception{
  var fs=FileSystem.get(new Configuration());
  var dir=java.nio.file.Path.of(args[0]);
  var streams=new HashMap<String,FSDataInputStream>();
  for(String p:List.of("rf","ec")){
   var in=fs.open(new Path("/pilot/"+p+"/sample"));
   streams.put(p,in);
   var field=DFSInputStream.class.getDeclaredField("locatedBlocks");
   field.setAccessible(true);
   var blocks=(LocatedBlocks)field.get(in.getWrappedStream());
   var block=blocks.getLastLocatedBlock();
   var actual=blocks.getLocatedBlocks().get(p.equals("rf")?1:0);
   var loc=actual.getLocations();
   if(p.equals("rf")){
    Arrays.sort(loc,Comparator.comparingInt(x->x.getXferPort()==19105?0:1));
    if(loc[0].getXferPort()!=19105)throw new IOException("RF placement");
   }else{
    byte[] idx=((LocatedStripedBlock)actual).getBlockIndices();
    boolean hit=false;
    for(int i=0;i<idx.length;i++)if(idx[i]==2&&loc[i].getXferPort()==19105)hit=true;
    if(!hit||idx.length!=5)throw new IOException("EC placement");
   }
  }
  byte[][] truth=new byte[64][];
  for(int i=43;i<64;i++)truth[i]=Probe.data(i);
  byte[] bytes=new byte[65536];
  for(var in:streams.values())for(int i=0;i<150;i++)in.readFully((long)(43+i%21)*(3<<20)+(2<<20),bytes);
  try(var out=new PrintWriter(dir.resolve("reads.csv").toFile())){
   out.println("trial,pass,stripe,offset,epoch_us,latency_us,ok");
   for(String trial:Files.readAllLines(dir.resolve("order"))){
    Files.createFile(dir.resolve("ready"+trial));
    while(!Files.exists(dir.resolve("go"+trial)))Thread.sleep(20);
    var in=streams.get(trial.split("_")[1]);
    int seed=Integer.parseInt(trial.split("_")[0]);
    for(int pass=0;pass<2;pass++){
     List<Integer> stripes=new ArrayList<>();
     for(int s=43;s<64;s++)stripes.add(s);
     Collections.shuffle(stripes,new Random(seed));
     for(int s:stripes){
      int offset=(2<<20)-((s+seed)%3)*32768;
      int pos=s*(3<<20)+offset;
      long epoch=System.currentTimeMillis()*1000,t=System.nanoTime();
      in.readFully(pos,bytes);
      long us=(System.nanoTime()-t)/1000;
      boolean ok=Arrays.equals(bytes,0,bytes.length,truth[s],offset,offset+bytes.length);
      out.println(trial+","+pass+","+s+","+pos+","+epoch+","+us+","+ok);
      if(!ok)throw new IOException("Mismatch");
     }
    }
    out.flush();
    Files.createFile(dir.resolve("done"+trial));
   }
  }
  fs.close();
 }
}
