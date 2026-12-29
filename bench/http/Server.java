import com.sun.net.httpserver.SimpleFileServer;
import java.net.*;
import java.nio.file.*;
class Server {
  public static void main(String[] a) {
    var s = SimpleFileServer.createFileServer(new InetSocketAddress("127.0.0.1", Integer.parseInt(a[0])), Path.of(a[1]).toAbsolutePath(), SimpleFileServer.OutputLevel.NONE);
    s.setExecutor(java.util.concurrent.Executors.newVirtualThreadPerTaskExecutor());
    s.start();
  }
}
