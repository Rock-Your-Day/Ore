// measure COMMAND...: runs it; the last line on standard error gives nanoseconds on the clock, microseconds of
// processor time, and the largest amount of memory it had, in KB. Small, so that its own memory does not count.
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
int main(int c, char **v) {
  struct timespec a, b; struct rusage u; int s;
  clock_gettime(CLOCK_MONOTONIC, &a);
  pid_t p = vfork();
  if (p == 0) { execvp(v[1], v + 1); _exit(127); }
  if (p < 0 || wait4(p, &s, 0, &u) < 0) return 126;
  clock_gettime(CLOCK_MONOTONIC, &b);
  dprintf(2, "\n%ld %ld %ld\n", (b.tv_sec - a.tv_sec) * 1000000000 + b.tv_nsec - a.tv_nsec, (u.ru_utime.tv_sec + u.ru_stime.tv_sec) * 1000000 + u.ru_utime.tv_usec + u.ru_stime.tv_usec, u.ru_maxrss);
  return WIFEXITED(s) ? WEXITSTATUS(s) : 128 + WTERMSIG(s);
}
