/* dissolve.cpp -- the order and pace of the original's screen dissolve (dissolve.h). */
#define MSC_IMPL /* the native C library, not the game's */
#include "port.h"
#include "dissolve.h"

void PixelDissolve::start(uint32_t count)
{
    total = count;
    revealed = 0;
    blocks = count / 65535u + (count % 65535u != 0);
    block = 0;
    lfsr = 1;
    /* (the first state, as timed_copy's first next step: state 1 itself is the last, before it
     * starts over) */
    lfsr = (lfsr & 1) ? (uint16_t)((lfsr >> 1) ^ 0xb400) : (uint16_t)(lfsr >> 1);
}

uint32_t PixelDissolve::next(void)
{
    for (;;) {
        if (block == blocks) { /* this state's pixels are all out: the shift register's next state */
            uint16_t l = lfsr;
            lfsr = (l & 1) ? (uint16_t)((l >> 1) ^ 0xb400) : (uint16_t)(l >> 1);
            block = 0;
        }
        uint32_t idx = block * 65535u + (uint16_t)(lfsr - 1);
        block++;
        if (idx < total) {
            revealed++;
            return idx;
        }
    }
}

uint64_t dissolve_us(int16_t pace)
{
    if (pace <= 0)
        return 0;
    /* The original aimed at 0x2260 / pace copies for each 70 Hz retrace (vga_retrace_delay);
     * its 0xFA00 bytes therefore take 0xFA00 * pace / (0x2260 * 70) seconds. */
    return (uint64_t)(uint16_t)pace * 0xfa00u * 1000000u / (0x2260u * 70u);
}
