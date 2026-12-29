// C has no hash map in its library, so this one brings its own.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { const char *word; size_t len; uint64_t hash; int64_t count; } Entry;
static Entry *table; static size_t cap = 1024, used;
static uint64_t hash_of(const char *w, size_t n) { uint64_t h = 14695981039346656037u; for (size_t i = 0; i < n; i++) h = (h ^ (unsigned char)w[i]) * 1099511628211u; return h; }
static Entry *place(Entry *t, size_t c, const char *w, size_t n, uint64_t h) {
  size_t i = h & (c - 1);
  while (t[i].word && !(t[i].hash == h && t[i].len == n && !memcmp(t[i].word, w, n))) i = (i + 1) & (c - 1);
  return &t[i];
}
static void add(const char *w, size_t n) {
  uint64_t h = hash_of(w, n); Entry *e = place(table, cap, w, n, h);
  if (e->word) { e->count++; return; }
  *e = (Entry){w, n, h, 1};
  if (++used * 2 > cap) {
    Entry *t = calloc(cap * 2, sizeof *t);
    for (size_t i = 0; i < cap; i++) if (table[i].word) *place(t, cap * 2, table[i].word, table[i].len, table[i].hash) = table[i];
    free(table); table = t; cap *= 2;
  }
}
static int before(const void *a, const void *b) {
  const Entry *x = a, *y = b;
  if (x->count != y->count) return x->count > y->count ? -1 : 1;
  int c = memcmp(x->word, y->word, x->len < y->len ? x->len : y->len);
  return c ? c : (x->len > y->len) - (x->len < y->len);
}
int main(void) {
  size_t size = 0, room = 1 << 16, n; char *text = malloc(room);
  while ((n = fread(text + size, 1, room - size, stdin)) > 0) { size += n; if (size == room) text = realloc(text, room *= 2); }
  table = calloc(cap, sizeof *table);
  for (size_t i = 0; i < size;) {
    while (i < size && (text[i] == ' ' || (text[i] >= '\t' && text[i] <= '\r'))) i++;
    size_t from = i;
    while (i < size && !(text[i] == ' ' || (text[i] >= '\t' && text[i] <= '\r'))) i++;
    if (i > from) add(text + from, i - from);
  }
  size_t k = 0;
  for (size_t i = 0; i < cap; i++) if (table[i].word) table[k++] = table[i];
  qsort(table, k, sizeof *table, before);
  for (size_t i = 0; i < k && i < 20; i++) printf("%.*s %ld\n", (int)table[i].len, table[i].word, table[i].count);
  free(table); free(text);
}
