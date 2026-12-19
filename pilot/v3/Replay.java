import java.io.*;
import java.util.*;
import java.nio.file.Files;
import org.apache.hadoop.fs.*;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.hdfs.DFSInputStream;
import org.apache.hadoop.hdfs.protocol.*;
public class Replay {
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
   out.println("trial,id,pos,start_ns,end_ns,ok");
   for(String trial:Files.readAllLines(dir.resolve("order"))){
    String[] parts=trial.split("_");
    var in=streams.get(parts[1]);
    int workers=Integer.parseInt(parts[3]);
    int[] offsets=Files.lines(dir.resolve(parts[0]+parts[2])).mapToInt(Integer::parseInt).toArray();
    var pool=java.util.concurrent.Executors.newFixedThreadPool(workers);
    var counter=new java.util.concurrent.atomic.AtomicInteger();
    var gate=new java.util.concurrent.CountDownLatch(1);
    var tasks=new ArrayList<java.util.concurrent.Future<?>>();
    for(int j=0;j<workers;j++)tasks.add(pool.submit(()->{
     byte[] b=new byte[65536];
     gate.await();
     for(int id;(id=counter.getAndIncrement())<offsets.length;){
      int pos=offsets[id],s=pos/(3<<20),off=pos%(3<<20);
      long t=System.nanoTime();
      in.readFully(pos,b);
      long end=System.nanoTime();
      boolean ok=Arrays.equals(b,0,b.length,truth[s],off,off+b.length);
      out.println(trial+","+id+","+pos+","+t+","+end+","+ok);
      if(!ok)throw new IOException("bad bytes");
     }
     return null;
    }));
    Files.createFile(dir.resolve("ready"+trial));
    while(!Files.exists(dir.resolve("go"+trial)))Thread.sleep(10);
    gate.countDown();
    pool.shutdown();
    for(var task:tasks)task.get();
    out.flush();
    Files.createFile(dir.resolve("done"+trial));
   }
  }
  fs.close();
 }
}
