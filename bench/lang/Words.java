import java.nio.charset.StandardCharsets;
import java.util.*;
class Words {
  public static void main(String[] args) throws Exception {
    var in = new StringTokenizer(new String(System.in.readAllBytes(), StandardCharsets.ISO_8859_1));
    var m = new HashMap<String, Integer>();
    while (in.hasMoreTokens()) m.merge(in.nextToken(), 1, Integer::sum);
    var all = new ArrayList<>(m.entrySet());
    all.sort((a, b) -> a.getValue().equals(b.getValue()) ? a.getKey().compareTo(b.getKey()) : b.getValue() - a.getValue());
    for (var e : all.subList(0, Math.min(20, all.size()))) System.out.println(e.getKey() + " " + e.getValue());
  }
}
