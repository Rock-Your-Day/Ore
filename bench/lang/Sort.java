class Sort {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  public static void main(String[] args) {
    int n = argument(args, 1000), x = (int) 2463534242L; long[] a = new long[n]; long sum = 0;
    for (int i = 0; i < n; i++) { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; a[i] = x & 0xffffffffL; }
    java.util.Arrays.sort(a);
    for (long v : a) sum = (sum * 31 + v) & 0xffffff;
    System.out.println(a[0] + " " + a[n / 2] + " " + a[n - 1] + " " + sum);
  }
}
