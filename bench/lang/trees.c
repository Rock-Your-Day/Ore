#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct Tree { struct Tree *left, *right; } Tree;
static Tree *grow(int64_t depth) {
  if (depth == 0) return NULL;
  Tree *t = malloc(sizeof *t);
  t->left = grow(depth - 1); t->right = grow(depth - 1);
  return t;
}
static int64_t count(const Tree *t) { return t ? 1 + count(t->left) + count(t->right) : 1; }
static void drop(Tree *t) { if (t) { drop(t->left); drop(t->right); free(t); } }
int main(int argc, char **argv) {
  int64_t deep = argc > 1 ? atoi(argv[1]) : 10;
  Tree *lasting = grow(deep);
  for (int64_t d = 4; d <= deep; d += 4) {
    int64_t times = (int64_t)1 << (deep - d + 4), sum = 0;
    for (int64_t i = 0; i < times; i++) { Tree *t = grow(d); sum += count(t); drop(t); }
    printf("%ld %ld %ld\n", times, d, sum);
  }
  printf("%ld\n", count(lasting));
  drop(lasting);
}
