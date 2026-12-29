// load PORT CLIENTS keep|close [SECONDS]: small requests to 127.0.0.1 for 4 seconds, either all on one connection per
// client or on a new connection for each. An answer counts only if it is whole, says 200
// and comes within a second.
#include <arpa/inet.h>
#include <netinet/tcp.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <unistd.h>
static int port, keep; static volatile int stop; static long done[256], bad[256];
static int dial(void) {
  struct sockaddr_in s = {AF_INET, htons(port)}; s.sin_addr.s_addr = htonl(0x7f000001);
  int f = socket(AF_INET, SOCK_STREAM, 0), one = 1; struct timeval most = {1, 0};
  setsockopt(f, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one); setsockopt(f, SOL_SOCKET, SO_RCVTIMEO, &most, sizeof most);
  if (connect(f, (void *)&s, sizeof s) < 0) { close(f); return -1; }
  return f;
}
static int ask(int f) {       // one request and its whole answer: 0 failed, 1 good, 2 good and the server ends the connection
  static const char *q[2] = {"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n", "GET / HTTP/1.1\r\nHost: x\r\n\r\n"};
  char b[4096]; int n = strlen(q[keep]), t = 0;
  if (write(f, q[keep], n) != n) return 0;
  while (t < 4095 && (n = read(f, b + t, 4095 - t)) > 0) {
    t += n; b[t] = 0;
    char *e = strstr(b, "\r\n\r\n"), *l = strcasestr(b, "content-length: ");
    if (e && l && b + t >= e + 4 + atoi(l + 16)) return memcmp(b, "HTTP/1.1 200", 12) ? 0 : strcasestr(b, "connection: close") ? 2 : 1;
  }
  return 0;
}
static void *client(void *a) {
  long k = (long)a; int f = -1;
  while (!stop) {
    if (f < 0) f = dial();
    int r = f >= 0 ? ask(f) : 0;
    if (r) done[k]++; else bad[k]++;
    if (f >= 0 && (r != 1 || !keep)) { close(f); f = -1; }
  }
  if (f >= 0) close(f);
  return 0;
}
int main(int c, char **v) {
  if (c < 4 || atoi(v[2]) > 256) return 2;
  port = atoi(v[1]); int n = atoi(v[2]); keep = !strcmp(v[3], "keep"); pthread_t t[256]; long d = 0, b = 0;
  for (long i = 0; i < n; i++) pthread_create(t + i, 0, client, (void *)i);
  int s = c > 4 ? atoi(v[4]) : 4; sleep(s); stop = 1;
  for (int i = 0; i < n; i++) { pthread_join(t[i], 0); d += done[i]; b += bad[i]; }
  printf("%d clients, %s: %ld requests per second, %ld failed\n", n, v[3], d / s, b);
}
