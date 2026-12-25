/* A sample from a sandbox. It is HARMLESS: in this training build it does nothing at all. Its only interest
 * is the address it would have called home to, which it keeps packed so that "strings" cannot read it.
 *
 * The config is one record: the magic "PKL1", then a one-byte key, then the length, then the address with
 * every byte XORed by the key. Unpack it to see where it points.
 *
 * What stands here is only a placeholder: app.py writes another key and address into every lab. */
#include <stdio.h>

static const unsigned char config[64] = "PKL1 the record of this lab is written here";

int main(void) {
    /* A real sample would decode this and open a connection. This build does not: it is for study only. */
    printf("night-harbor sample (training build)\n");
    printf("Beacon is disabled. Nothing is sent anywhere.\n");
    (void)config;
    return 0;
}
