class MandelPar {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  static int steps(double cx, double cy) {
    double x = 0, y = 0;
    for (int k = 0; k < 100; k++) {
      double a = x * x, b = y * y;
      if (a + b > 4) return k;
      y = 2 * x * y + cy; x = a - b + cx;
    }
    return 100;
  }
  static long line(int i, int n) { long s = 0; for (int j = 0; j < n; j++) s += steps((double) j * 3 / n - 2, (double) i * 2 / n - 1); return s; }
  public static void main(String[] args) {
    int n = argument(args, 200);
    System.out.println(java.util.stream.IntStream.range(0, n).parallel().mapToLong(i -> line(i, n)).sum());
  }
}
