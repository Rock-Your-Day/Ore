class Matmul {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  static void product(float[] c, float[] a, float[] b, int n) {
    for (int i = 0; i < n; i++)
      for (int k = 0; k < n; k++) {
        float x = a[i * n + k]; int line = i * n, from = k * n;
        for (int j = 0; j < n; j++) c[line + j] += x * b[from + j];
      }
  }
  public static void main(String[] args) {
    int n = argument(args, 100); float[] a = new float[n * n], b = new float[n * n], c = new float[n * n]; double t = 0;
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { a[i * n + j] = i * j % 7; b[i * n + j] = (i + j) % 5; }
    product(c, a, b, n);
    for (float x : c) t += x;
    System.out.printf("%.1f %.1f%n", t, c[n * n - 1]);
  }
}
