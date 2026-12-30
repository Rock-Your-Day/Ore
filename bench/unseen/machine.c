#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
enum kind { SET, ADD, SUB, MUL, AND, COPY, JUMPIF, HALT };
struct op { enum kind kind; int64_t a, b; };
static int64_t run(const struct op *code, int64_t n) {
  int64_t reg[8] = {n}, at = 0;
  for (;;) {
    const struct op *o = &code[at++];
    switch (o->kind) {
      case SET: reg[o->a] = o->b; break;
      case ADD: reg[o->a] += reg[o->b]; break;
      case SUB: reg[o->a] -= reg[o->b]; break;
      case MUL: reg[o->a] *= reg[o->b]; break;
      case AND: reg[o->a] &= reg[o->b]; break;
      case COPY: reg[o->a] = reg[o->b]; break;
      case JUMPIF: if (reg[o->a]) at = o->b; break;
      case HALT: return reg[1];
    }
  }
}
int main(int argc, char **argv) {
  struct op *code = malloc(16 * sizeof *code); int n = 0;
#define PUSH(k, x, y) code[n++] = (struct op){k, x, y}
  PUSH(SET, 1, 1); PUSH(SET, 2, 1); PUSH(SET, 5, 1103515245); PUSH(SET, 6, 0x7fffffff);
  PUSH(SET, 3, 10);
  PUSH(MUL, 1, 5); PUSH(ADD, 1, 3); PUSH(AND, 1, 6); PUSH(COPY, 4, 1); PUSH(SUB, 3, 2); PUSH(JUMPIF, 3, 5);
  PUSH(SUB, 0, 2); PUSH(JUMPIF, 0, 4); PUSH(HALT, 0, 0);
  printf("%lld\n", (long long)run(code, argc > 1 ? atoi(argv[1]) : 1000));
  free(code);
}
