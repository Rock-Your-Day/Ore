class Fannkuch {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  public static void main(String[] args) {
    int n = argument(args, 7), most = 0, turn = 0, r = n; long check = 0;
    int[] p = new int[n], q = new int[n], count = new int[n];
    for (int i = 0; i < n; i++) p[i] = i;
    for (;;) {
      while (r != 1) { count[r - 1] = r; r--; }
      System.arraycopy(p, 0, q, 0, n);
      int flips = 0, k = q[0];
      while (k != 0) {
        for (int i = 0, j = k; i < j; i++, j--) { int t = q[i]; q[i] = q[j]; q[j] = t; }
        flips++; k = q[0];
      }
      most = Math.max(most, flips);
      check += (turn & 1) == 0 ? flips : -flips;
      for (;;) {
        if (r == n) { System.out.println(check + " " + most); return; }
        int first = p[0];
        for (int i = 0; i < r; i++) p[i] = p[i + 1];
        p[r] = first;
        if (--count[r] > 0) break;
        r++;
      }
      turn++;
    }
  }
}
