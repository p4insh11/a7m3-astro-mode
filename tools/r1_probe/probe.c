/* Read-only A7M3 4.03 boot-time RTOS signature probe.
 * No code patching, direct dereference, device I/O, or persistent state.
 * Deliberately refuse to stay loaded, even on successful match.
 */
#include "expected.h"
extern long probe_kernel_read(void *dst, const void *src, unsigned long size);
extern int printk(const char *fmt, ...);
int init_module(void)
{
    unsigned char actual[96];
    unsigned int i;
    long rc = probe_kernel_read(actual, (const void *)0x6391c292UL, sizeof(actual));
    if (rc) {
        printk("<4>a7m3_r1_probe: READ_FAILED rc=%ld; no patch\n", rc);
        return -125;
    }
    for (i = 0; i < sizeof(actual); ++i) {
        if (actual[i] != expected[i]) {
            printk("<4>a7m3_r1_probe: MISMATCH offset=%u; no patch\n", i);
            return -125;
        }
    }
    printk("<6>a7m3_r1_probe: STOCK_MATCH 96 bytes at 6391c292; no patch\n");
    return -125;
}
void cleanup_module(void) {}
