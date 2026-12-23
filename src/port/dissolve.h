/* dissolve.h -- the original's pixel dissolve.
 *
 * The vgacopy module's timed_copy copied the screen to the VGA display in the order of a 16-bit
 * shift register (taps B400h), pacing the copies by the game's speed argument. OpenCol uses the
 * same order for its own wide screens: they are more than the shift register's 65 535 states, so
 * that many pixels at a time move together, each block of 65 535 in the same order. A screen no
 * larger than the original's is its order exactly. */
#ifndef PORT_DISSOLVE_H
#define PORT_DISSOLVE_H
#include <stdint.h>

struct PixelDissolve {
    uint32_t total = 0;    /* the pixels the dissolve covers */
    uint32_t revealed = 0; /* how many have been brought over so far */
    uint16_t lfsr = 1;     /* the shift register's state */
    uint32_t block = 0;    /* the block of 65 535 pixels this state is at, and how many there are */
    uint32_t blocks = 0;

    void start(uint32_t count);
    uint32_t next(void); /* the next pixel in the original's order; revealed < total required */
};

/* the time the original's pace argument gives the 64 000 bytes (0.83 s for refresh_map's 8) */
uint64_t dissolve_us(int16_t pace);

#endif
