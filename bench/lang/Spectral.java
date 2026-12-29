class Spectral {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  static double cell(long i, long j) { return 1.0 / ((i + j) * (i + j + 1) / 2 + i + 1); }
  static void times(double[] out, double[] v) { for (int i = 0; i < out.length; i++) { double s = 0; for (int j = 0; j < v.length; j++) s += cell(i, j) * v[j]; out[i] = s; } }
  static void turned(double[] out, double[] v) { for (int i = 0; i < out.length; i++) { double s = 0; for (int j = 0; j < v.length; j++) s += cell(j, i) * v[j]; out[i] = s; } }
  public static void main(String[] args) {
    int n = argument(args, 100);
    double[] u = new double[n], v = new double[n], t = new double[n];
    java.util.Arrays.fill(u, 1);
    for (int k = 0; k < 10; k++) { times(t, u); turned(v, t); times(t, v); turned(u, t); }
    double a = 0, b = 0;
    for (int i = 0; i < n; i++) { a += u[i] * v[i]; b += v[i] * v[i]; }
    System.out.printf("%.9f%n", Math.sqrt(a / b));
  }
}
