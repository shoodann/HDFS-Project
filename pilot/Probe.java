import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.LockSupport;
import org.apache.hadoop.fs.*;
import org.apache.hadoop.conf.Configuration;
public class Probe {
 static byte[] data(int stripe){
  byte[] b=new byte[3<<20]; new Random(4200L+stripe).nextBytes(b); return b;
 }
 public static void main(String[] args)throws Exception{
  try(FileSystem fs=FileSystem.get(new Configuration())){
   if(!fs.getUri().toString().equals("hdfs://127.0.0.1:19000"))throw new IllegalStateException(fs.getUri().toString());
   Path file=new Path("/pilot/"+args[0]+"/sample");
   if(!fs.exists(file)){
    try(FSDataOutputStream out=fs.create(file,false)){for(int i=0;i<64;i++)out.write(data(i));}
   }
   if(fs.getFileStatus(file).getLen()!=(192L<<20))throw new Exception("Incomplete dataset");
   byte[][] expected=new byte[64][];
   for(int i=0;i<64;i++)expected[i]=data(i);
   try(FSDataInputStream in=fs.open(file)){
    int rate=Integer.parseInt(args[1]),count=Integer.parseInt(args[2]);
    ExecutorService pool=Executors.newFixedThreadPool(8);
    Random rng=new Random(42);
    System.out.println("id,offset,shape,scheduled_us,start_us,end_us,status");
    long wall=System.currentTimeMillis()*1000,zero=System.nanoTime();
    for(int j=0;j<count;j++){
     int id=j,s=rng.nextInt(64),shift=j%2==0?32768:(rng.nextBoolean()?65536:0);
     int offset=(1+rng.nextInt(2))*1048576-shift,pos=s*(3<<20)+offset;
     long due=j*1000000000L/rate;
     while(System.nanoTime()-zero<due)LockSupport.parkNanos(due-(System.nanoTime()-zero));
     pool.submit(()->{
      byte[] b=new byte[65536];long start=System.nanoTime()-zero;
      String status="ok";
      try{in.readFully(pos,b);}catch(Exception e){status=e.getClass().getSimpleName();}
      long end=System.nanoTime()-zero;
      if(status.equals("ok")&&!Arrays.equals(b,0,b.length,expected[s],offset,offset+b.length))status="corrupt";
      System.out.println(id+","+pos+","+(id%2==0?"cross":"within")+","+(wall+due/1000)+","+(wall+start/1000)+","+(wall+end/1000)+","+status);
     });
    }
    pool.shutdown();if(!pool.awaitTermination(5,TimeUnit.MINUTES))throw new Exception("queue timeout");
   }
  }
 }
}
