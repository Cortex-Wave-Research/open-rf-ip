#include "openrf.h"

typedef unsigned int u32;
static volatile u32 *const csr = (volatile u32 *)OPENRF_BASE;
static volatile u32 *const mailbox = (volatile u32 *)MAILBOX_BASE;
static u32 rd(u32 offset) { return csr[offset >> 2]; }
static void wr(u32 offset, u32 value) { csr[offset >> 2] = value; }
static void command(u32 value) { wr(ADDR_COMMAND, value); }
static __attribute__((noreturn)) void fail(u32 code) {
    *mailbox = 0xdead0000u | code;
    for (;;) __asm__ volatile("j .");
}
static void require(u32 ok, u32 code) { if (!ok) fail(code); }

int main(void) {
    *mailbox = 0x10; /* Firmware reached C entry. */
    require(rd(ADDR_IP_ID) == IP_ID_VALUE, 1);
    require(rd(ADDR_ABI_VERSION) == ABI_VERSION_VALUE, 2);
    require(rd(ADDR_CAPABILITIES) == (CAP_COMPACT | CAP_CHIRP | CAP_REPEAT | CAP_PAUSE), 3);
    wr(ADDR_MODE, MODE_CHIRP);

    /* Approximately 0.5 to 2.0 MHz over 10,000 samples at 12 MHz. */
    wr(ADDR_CHIRP_START_LO, 0x0aaaaaab);
    wr(ADDR_CHIRP_START_HI, 0);
    wr(ADDR_CHIRP_STEP_LO, 0x0000d1b7);
    wr(ADDR_CHIRP_STEP_HI, 0);
    wr(ADDR_CHIRP_LENGTH, 10000);
    wr(ADDR_CHIRP_CONFIG, CHIRP_REPEAT);
    command(CMD_COMMIT);
    require(rd(ADDR_CONFIG_SEQUENCE) == 1, 4);
    require((rd(ADDR_STATUS) & STATUS_CONFIG_VALID) != 0, 5);

    wr(ADDR_RUN_CONTROL, RUN_ENABLE);
    command(CMD_START);
    require((rd(ADDR_STATUS) & STATUS_BUSY) != 0, 6);
    *mailbox = 0x600d600d; /* Firmware completed setup; repeat is running. */
    for (;;) __asm__ volatile("j .");
}
