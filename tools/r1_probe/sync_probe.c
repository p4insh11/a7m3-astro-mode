/* Linux-only synchronization rehearsal; does not modify target or flush cache. */
#include "expected.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int printk(const char *fmt, ...);
extern int stop_machine(int (*fn)(void *), void *data, const void *cpus);
extern void on_each_cpu(void (*fn)(void *), void *data, int wait);
static volatile unsigned int visited[4];
static volatile unsigned int callback_seen;
static int stock_check(void *arg)
{
    unsigned char actual[96];
    unsigned int i;
    (void)arg;
    callback_seen=1;
    if (probe_kernel_read(actual,(const void *)0x6391c292UL,sizeof(actual)))
        return -14;
    for (i=0;i<sizeof(actual);i++)
        if (actual[i]!=expected[i]) return -22;
    return 0;
}
static void mark_cpu(void *arg)
{
    unsigned int mpidr;
    (void)arg;
    __asm__ volatile("mrc p15, 0, %0, c0, c0, 5" : "=r"(mpidr));
    mpidr &= 0xff;
    if (mpidr<4) visited[mpidr]=1;
}
int init_module(void)
{
    unsigned int i,mask=0;
    int ret=stop_machine(stock_check,0,0);
    if (ret || !callback_seen) {
        printk("<4>a7m3_sync_probe: STOP_CHECK_FAILED ret=%d callback=%u; no patch\n",ret,callback_seen);
        return -125;
    }
    on_each_cpu(mark_cpu,0,1);
    for(i=0;i<4;i++) if(visited[i]) mask|=1u<<i;
    printk("<6>a7m3_sync_probe: STOP_STOCK_MATCH Linux CPU mask=%x; no patch, no RTOS pause proof\n",mask);
    return -125;
}
void cleanup_module(void) {}
