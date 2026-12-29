class Trees {
  static int argument(String[] a, int other) { return a.length > 0 ? Integer.parseInt(a[0]) : other; }
  record Tree(Tree left, Tree right) {}
  static Tree grow(int depth) { return depth == 0 ? null : new Tree(grow(depth - 1), grow(depth - 1)); }
  static int count(Tree t) { return t == null ? 1 : 1 + count(t.left) + count(t.right); }
  public static void main(String[] args) {
    int deep = argument(args, 10); Tree lasting = grow(deep);
    for (int d = 4; d <= deep; d += 4) {
      int times = 1 << (deep - d + 4); long sum = 0;
      for (int i = 0; i < times; i++) sum += count(grow(d));
      System.out.println(times + " " + d + " " + sum);
    }
    System.out.println(count(lasting));
  }
}
